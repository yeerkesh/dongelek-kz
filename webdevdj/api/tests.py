"""
Automatic tests of the Dongelek.kz API.   Run:   python manage.py test

They use a temporary database: your real data (db.sqlite3) is not touched.
"""
import json
import os
from datetime import date
from unittest import mock

from django.contrib.auth.hashers import PBKDF2PasswordHasher
from django.contrib.auth.models import User
from django.core.cache import cache
from django.core.management import call_command
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase

from .models import Car, CarBrand, Message, Profile

STRONG = 'Zx9!qwerty-77'     # a password that passes the password rules


class FastHasher(PBKDF2PasswordHasher):
    """Only for the tests: the real password hashing is slow on purpose (1 200 000 rounds)."""
    iterations = 1000


FAST = override_settings(PASSWORD_HASHERS=['api.tests.FastHasher'])


def client_for(user=None):
    c = APIClient()
    if user:
        c.force_authenticate(user)
    return c


@FAST
class BaseTest(APITestCase):
    """Common data: two users, an admin, a brand and one car of Alice."""

    def setUp(self):
        cache.clear()                       # the request limits are counted in the cache
        self.alice = User.objects.create_user('alice', 'a@a.kz', STRONG)
        self.bob = User.objects.create_user('bob', 'b@b.kz', STRONG)
        self.boss = User.objects.create_user('boss', 'boss@a.kz', STRONG, is_staff=True)
        self.brand = CarBrand.objects.create(name='TestBrand')
        self.payload = {
            'title': 'BMW X5', 'brand': self.brand.id, 'price': 36_000_000, 'year': 2019,
            'mileage': 46_000, 'description': 'Good condition, one owner',
        }
        res = client_for(self.alice).post('/api/cars-cbv/', self.payload, format='json')
        self.assertEqual(res.status_code, 201)
        self.car = Car.objects.get(pk=res.json()['id'])

    def send(self, sender, receiver, text='hello', car=None):
        return client_for(sender).post('/api/messages/', {
            'receiver': receiver.id, 'car': (car or self.car).id, 'text': text}, format='json')


# ---------------------------------------------------------------- accounts
class AccountTests(BaseTest):
    def register(self, **kw):
        data = {'username': 'newguy', 'email': 'n@n.kz', 'password': STRONG, **kw}
        return APIClient().post('/api/register/', data, format='json')

    def test_register_and_login(self):
        self.assertEqual(self.register().status_code, 201)
        res = APIClient().post('/api/login/', {'username': 'newguy', 'password': STRONG}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertIn('access', res.json())
        self.assertIn('refresh', res.json())

    def test_weak_and_invalid_data_is_refused(self):
        for pw in ('12345678', 'password', 'qwertyui'):
            self.assertEqual(self.register(password=pw).json()['code'], 'password_weak', pw)
        self.assertEqual(self.register(password='123').json()['code'], 'password_short')
        self.assertEqual(self.register(email='nope').json()['code'], 'email_invalid')
        self.assertEqual(self.register(username='a b!').json()['code'], 'username_invalid')
        self.assertEqual(self.register(username='<script>x</script>').json()['code'], 'username_invalid')
        self.assertEqual(self.register(username='ab').json()['code'], 'username_invalid')

    def test_duplicate_username_ignores_case(self):
        self.assertEqual(self.register(username='ALICE').json()['code'], 'username_taken')

    def test_register_cannot_create_admin(self):
        self.register(is_staff=True, is_superuser=True)
        user = User.objects.get(username='newguy')
        self.assertFalse(user.is_staff or user.is_superuser)

    def test_wrong_password_and_blocked_user(self):
        c = APIClient()
        self.assertEqual(c.post('/api/login/', {'username': 'bob', 'password': 'wrong'}, format='json').status_code, 401)
        self.bob.is_active = False
        self.bob.save()
        self.assertEqual(c.post('/api/login/', {'username': 'bob', 'password': STRONG}, format='json').status_code, 401)

    def test_token_contains_name_and_role(self):
        import base64, json
        token = APIClient().post('/api/login/', {'username': 'boss', 'password': STRONG}, format='json').json()['access']
        part = token.split('.')[1]
        claims = json.loads(base64.urlsafe_b64decode(part + '=' * (-len(part) % 4)))
        self.assertEqual(claims['username'], 'boss')
        self.assertTrue(claims['is_staff'])

    def test_logout_cancels_the_refresh_token(self):
        c = APIClient()
        tokens = c.post('/api/login/', {'username': 'bob', 'password': STRONG}, format='json').json()
        self.assertEqual(c.post('/api/refresh/', {'refresh': tokens['refresh']}, format='json').status_code, 200)
        self.assertEqual(c.post('/api/logout/', {'refresh': tokens['refresh']}, format='json').status_code, 204)
        self.assertEqual(c.post('/api/refresh/', {'refresh': tokens['refresh']}, format='json').status_code, 401)
        # logout never leaks information
        self.assertEqual(c.post('/api/logout/', {'refresh': 'garbage'}, format='json').status_code, 204)

    def test_profile(self):
        c = client_for(self.bob)
        self.assertEqual(APIClient().get('/api/profile/').status_code, 401)
        res = c.put('/api/profile/', {'phone': '+7 777 123 45 67', 'city': 'Almaty', 'is_staff': True}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()['city'], 'Almaty')
        self.assertFalse(User.objects.get(pk=self.bob.pk).is_staff)         # no self-promotion
        self.assertEqual(c.put('/api/profile/', {'phone': 'abc'}, format='json').json()['code'], 'phone_invalid')
        self.assertEqual(c.put('/api/profile/', {'email': 'nope'}, format='json').json()['code'], 'email_invalid')
        self.assertEqual(c.put('/api/profile/', {'email': 'a@a.kz'}, format='json').status_code, 400)   # taken


# ------------------------------------------------------------ request limits
class ThrottleTests(BaseTest):
    def test_login_is_limited(self):
        codes = [APIClient().post('/api/login/', {'username': 'bob', 'password': f'x{i}'}, format='json').status_code
                 for i in range(12)]
        self.assertEqual(codes[:10], [401] * 10)
        self.assertEqual(codes[10:], [429, 429])

    def test_fake_forwarded_header_does_not_help(self):
        codes = [APIClient(HTTP_X_FORWARDED_FOR=f'10.0.0.{i}').post(
            '/api/login/', {'username': 'bob', 'password': 'x'}, format='json').status_code for i in range(12)]
        self.assertIn(429, codes)

    def test_registration_is_limited(self):
        codes = [APIClient().post('/api/register/', {'username': f'spam{i}', 'email': f's{i}@s.kz', 'password': STRONG},
                                  format='json').status_code for i in range(12)]
        self.assertEqual(codes.count(201), 10)
        self.assertEqual(codes.count(429), 2)

    def test_phone_numbers_cannot_be_collected(self):
        Car.objects.filter(pk=self.car.pk).update(phone='+7 777 123 45 67')
        codes = [APIClient().get(f'/api/cars-cbv/{self.car.id}/phone/').status_code for _ in range(32)]
        self.assertEqual(codes.count(200), 30)
        self.assertEqual(codes.count(429), 2)

    def test_messages_are_limited_but_reading_is_not(self):
        codes = [self.send(self.bob, self.alice, f'hi {i}').status_code for i in range(42)]
        self.assertEqual(codes.count(201), 40)
        self.assertEqual(codes.count(429), 2)
        self.assertEqual(client_for(self.bob).get('/api/conversations/').status_code, 200)


# ----------------------------------------------------------- access control
class AccessControlTests(BaseTest):
    def test_guest_cannot_use_private_pages(self):
        for url in ('/api/profile/', '/api/messages/', '/api/my-cars/', '/api/conversations/',
                    '/api/unread-count/', '/api/manage/stats/', '/api/manage/users/'):
            self.assertEqual(APIClient().get(url).status_code, 401, url)

    def test_normal_user_cannot_open_admin_api(self):
        for url in ('/api/manage/stats/', '/api/manage/cars/', '/api/manage/users/',
                    '/api/manage/brands/', '/api/manage/messages/'):
            self.assertEqual(client_for(self.bob).get(url).status_code, 403, url)
            self.assertEqual(client_for(self.boss).get(url).status_code, 200, url)

    def test_only_the_owner_edits_or_deletes_an_ad(self):
        url = f'/api/cars-cbv/{self.car.id}/'
        self.assertEqual(client_for(self.bob).put(url, self.payload, format='json').status_code, 403)
        self.assertEqual(client_for(self.bob).delete(url).status_code, 403)
        self.assertEqual(client_for(self.alice).put(url, {**self.payload, 'price': 30_000_000}, format='json').status_code, 200)
        self.assertEqual(client_for(self.alice).delete(url).status_code, 204)

    def test_extra_fields_are_ignored(self):
        res = client_for(self.bob).post('/api/cars-cbv/', {**self.payload, 'owner': self.alice.id, 'views_count': 9999},
                                        format='json').json()
        self.assertEqual(res['owner'], self.bob.id)
        self.assertEqual(res['views_count'], 0)
        url = f'/api/cars-cbv/{self.car.id}/'
        client_for(self.alice).put(url, {**self.payload, 'owner': self.bob.id}, format='json')
        self.car.refresh_from_db()
        self.assertEqual(self.car.owner_id, self.alice.id)

    def test_nobody_reads_other_peoples_messages(self):
        self.send(self.bob, self.alice, 'secret deal')
        carol = User.objects.create_user('carol', password=STRONG)
        thread = client_for(carol).get(f'/api/conversations/{self.car.id}/{self.bob.id}/').json()
        self.assertEqual(thread['messages'], [])
        self.assertEqual(client_for(carol).get('/api/conversations/').json(), [])
        self.assertEqual(client_for(carol).get('/api/messages/').json(), [])

    def test_attack_strings_do_not_break_search(self):
        for text in ("' OR 1=1 --", '"; DROP TABLE api_car; --', '<script>alert(1)</script>'):
            self.assertEqual(client_for(self.boss).get('/api/search/', {'q': text}).status_code, 200)
            self.assertEqual(client_for(self.boss).get('/api/manage/cars/', {'q': text}).status_code, 200)
        self.assertTrue(Car.objects.exists())


# --------------------------------------------------------------------- ads
class AdTests(BaseTest):
    def test_create_with_details_and_extra_photos(self):
        res = client_for(self.bob).post('/api/cars-cbv/', {
            **self.payload, 'city': 'Almaty', 'body_type': 'sedan', 'engine_volume': 2.0,
            'fuel_type': 'petrol', 'transmission': 'robot', 'drive': 'full',
            'extra_images': ['https://example.com/2.jpg', 'https://example.com/3.jpg']}, format='json')
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data['images'], ['https://example.com/2.jpg', 'https://example.com/3.jpg'])
        self.assertEqual(data['brand_name'], 'TestBrand')
        self.assertEqual(data['owner_username'], 'bob')

    def test_limits_of_the_form(self):
        y = date.today().year
        bad = {'year 2030': {'year': 2030}, 'year 1900': {'year': 1900}, 'price -15': {'price': -15},
               'price 5': {'price': 5}, 'price huge': {'price': 5e12}, 'mileage -1': {'mileage': -1},
               'mileage huge': {'mileage': 9_000_000}, 'engine 50': {'engine_volume': 50},
               'short title': {'title': 'ab'}, 'blank title': {'title': '     '},
               'short text': {'description': 'short'}, 'bad phone': {'phone': 'abc'},
               'bad city': {'city': '123'}, 'ftp photo': {'image_url': 'ftp://example.com/a.jpg'},
               'js photo': {'image_url': 'javascript:alert(1)'}, 'ftp extra': {'extra_images': ['ftp://example.com/a.jpg']},
               'too many photos': {'extra_images': [f'https://example.com/{i}.jpg' for i in range(11)]}}
        for name, change in bad.items():
            res = client_for(self.bob).post('/api/cars-cbv/', {**self.payload, **change}, format='json')
            self.assertEqual(res.status_code, 400, name)
        ok = {f'year {y + 1}': {'year': y + 1}, 'mileage 0': {'mileage': 0}, 'engine 2.0': {'engine_volume': 2.0},
              'phone': {'phone': '+7 705 123 45 67'}, 'city': {'city': 'Nur-Sultan'}}
        for name, change in ok.items():
            res = client_for(self.bob).post('/api/cars-cbv/', {**self.payload, **change}, format='json')
            self.assertEqual(res.status_code, 201, name)

    def test_phone_is_hidden_until_the_button_is_pressed(self):
        Profile.objects.create(user=self.alice, phone='+7 705 111 22 33')
        url = f'/api/cars-cbv/{self.car.id}/'
        guest = APIClient().get(url).json()
        self.assertNotIn('phone', guest)
        self.assertTrue(guest['has_phone'])                     # from the profile
        self.assertEqual(APIClient().get(url + 'phone/').json()['phone'], '+7 705 111 22 33')
        self.assertNotIn('phone', APIClient().get('/api/cars-cbv/').json()[0])
        client_for(self.alice).put(url, {**self.payload, 'phone': '+7 777 000 11 22'}, format='json')
        self.assertEqual(client_for(self.alice).get(url).json()['phone'], '+7 777 000 11 22')   # owner sees it

    def test_car_without_any_phone(self):
        self.assertFalse(APIClient().get(f'/api/cars-cbv/{self.car.id}/').json()['has_phone'])
        self.assertEqual(APIClient().get(f'/api/cars-cbv/{self.car.id}/phone/').status_code, 404)

    def test_views_are_counted_but_not_for_the_owner(self):
        url = f'/api/cars-cbv/{self.car.id}/'
        client_for(self.alice).get(url)
        self.assertEqual(APIClient().get(url).json()['views_count'], 1)
        self.assertEqual(client_for(self.bob).get(url).json()['views_count'], 2)
        self.assertEqual(client_for(self.alice).get(url).json()['views_count'], 2)

    def test_brand_list_is_sorted_and_only_admin_adds_brands(self):
        names = [b['name'] for b in APIClient().get('/api/brands/').json()]
        self.assertEqual(names, sorted(names, key=str.casefold))
        self.assertGreater(len(names), 60)                    # brands added by the migration
        self.assertEqual(APIClient().post('/api/brands/', {'name': 'X'}, format='json').status_code, 403)
        self.assertEqual(client_for(self.bob).post('/api/brands/', {'name': 'X'}, format='json').status_code, 403)
        self.assertEqual(client_for(self.boss).post('/api/brands/', {'name': 'X'}, format='json').status_code, 201)


# ---------------------------------------------------------------- messages
class MessageTests(BaseTest):
    def test_who_can_write_to_whom(self):
        self.assertEqual(self.send(self.bob, self.alice).status_code, 201)         # buyer -> owner
        self.assertEqual(self.send(self.alice, self.bob).status_code, 201)         # owner replies
        carol = User.objects.create_user('carol', password=STRONG)
        self.assertEqual(self.send(self.bob, carol).status_code, 400)              # not the owner
        self.assertEqual(self.send(self.bob, self.bob).status_code, 400)           # to himself
        self.assertEqual(self.send(self.alice, carol).status_code, 400)            # no conversation yet
        self.assertEqual(APIClient().post('/api/messages/', {}, format='json').status_code, 401)

    def test_text_limits_and_read_only_fields(self):
        self.assertEqual(self.send(self.bob, self.alice, '   ').status_code, 400)
        self.assertEqual(self.send(self.bob, self.alice, 'a' * 2001).status_code, 400)
        res = client_for(self.bob).post('/api/messages/', {
            'receiver': self.alice.id, 'car': self.car.id, 'text': 'hi',
            'sender': self.alice.id, 'is_read': True}, format='json').json()
        self.assertEqual(res['sender'], self.bob.id)
        self.assertFalse(res['is_read'])

    def test_conversations_unread_counter_and_reading(self):
        self.send(self.bob, self.alice, 'price?')
        self.send(self.bob, self.alice, 'still there?')
        alice = client_for(self.alice)
        self.assertEqual(alice.get('/api/unread-count/').json()['count'], 2)
        conv = alice.get('/api/conversations/').json()
        self.assertEqual((conv[0]['other_username'], conv[0]['unread'], conv[0]['last_text']), ('bob', 2, 'still there?'))
        thread = alice.get(f'/api/conversations/{self.car.id}/{self.bob.id}/').json()
        self.assertEqual([m['text'] for m in thread['messages']], ['price?', 'still there?'])
        self.assertEqual(alice.get('/api/unread-count/').json()['count'], 0)       # opened = read


# ------------------------------------------------------------------ search
class SearchTests(BaseTest):
    def search(self, q):
        return APIClient().get('/api/search/', {'q': q}).json()

    def test_search_finds_ads_brands_and_sellers(self):
        Profile.objects.create(user=self.alice, city='Almaty')
        data = self.search('testbrand')
        self.assertEqual([b['name'] for b in data['brands']], ['TestBrand'])
        self.assertEqual(data['brands'][0]['cars_count'], 1)
        self.assertEqual([c['title'] for c in self.search('x5')['cars']], ['BMW X5'])
        self.assertEqual(len(self.search('2019')['cars']), 1)                        # by year
        self.assertEqual([s['username'] for s in self.search('ALICE')['sellers']], ['alice'])
        self.assertEqual([s['username'] for s in self.search('almaty')['sellers']], ['alice'])

    def test_cyrillic_search_ignores_case(self):
        client_for(self.bob).post('/api/cars-cbv/', {**self.payload, 'title': 'Седан ЛЕГКОВОЙ',
                                                    'description': 'Отличное состояние машины'}, format='json')
        self.assertEqual(len(self.search('седан')['cars']), 1)
        self.assertEqual(len(self.search('СОСТОЯНИЕ')['cars']), 1)

    def test_inactive_ads_and_short_queries_are_not_shown(self):
        Car.objects.filter(pk=self.car.pk).update(is_active=False)
        self.assertEqual(self.search('bmw')['cars'], [])
        self.assertEqual(self.search('b'), {'query': 'b', 'cars': [], 'brands': [], 'sellers': []})

    def test_seller_page_does_not_leak_private_data(self):
        Profile.objects.create(user=self.alice, phone='+7 705 111 22 33', city='Almaty')
        body = APIClient().get(f'/api/sellers/{self.alice.id}/').content.decode()
        self.assertNotIn('a@a.kz', body)
        self.assertNotIn('111 22 33', body)
        self.assertEqual(APIClient().get('/api/sellers/99999/').status_code, 404)


# --------------------------------------------------------------- admin API
class AdminApiTests(BaseTest):
    def setUp(self):
        super().setUp()
        self.admin = client_for(self.boss)

    def test_dashboard_numbers(self):
        s = self.admin.get('/api/manage/stats/').json()
        self.assertEqual((s['users'], s['admins'], s['cars']), (3, 1, 1))
        self.assertEqual(s['cars_by_brand'], [{'name': 'TestBrand', 'count': 1}])

    def test_brands_crud(self):
        res = self.admin.post('/api/manage/brands/', {'name': '  New   Brand '}, format='json')
        self.assertEqual((res.status_code, res.json()['name']), (201, 'New Brand'))
        self.assertEqual(self.admin.post('/api/manage/brands/', {'name': 'new brand'}, format='json').status_code, 400)
        bid = res.json()['id']
        self.assertEqual(self.admin.patch(f'/api/manage/brands/{bid}/', {'name': 'Renamed'}, format='json').json()['name'], 'Renamed')
        self.assertEqual(self.admin.delete(f'/api/manage/brands/{bid}/').status_code, 204)
        refused = self.admin.delete(f'/api/manage/brands/{self.brand.id}/')           # it has an ad
        self.assertEqual((refused.status_code, refused.json()['code']), (400, 'brand_has_cars'))

    def test_users_crud_roles_and_blocking(self):
        res = self.admin.post('/api/manage/users/', {'username': 'newbie', 'email': 'n@n.kz', 'password': STRONG}, format='json')
        self.assertEqual(res.status_code, 201)
        self.assertNotIn('password', res.json())
        uid = res.json()['id']
        self.assertEqual(self.admin.post('/api/manage/users/', {'username': 'x1', 'email': 'x@x.kz'}, format='json').status_code, 400)
        self.assertEqual(self.admin.post('/api/manage/users/', {'username': 'x2', 'email': 'x@x.kz', 'password': '12345678'}, format='json').status_code, 400)
        self.assertTrue(self.admin.patch(f'/api/manage/users/{uid}/', {'is_staff': True}, format='json').json()['is_staff'])
        self.assertFalse(self.admin.patch(f'/api/manage/users/{uid}/', {'is_active': False}, format='json').json()['is_active'])
        self.assertEqual(APIClient().post('/api/login/', {'username': 'newbie', 'password': STRONG}, format='json').status_code, 401)
        self.assertEqual(self.admin.delete(f'/api/manage/users/{uid}/').status_code, 204)

    def test_admin_cannot_lock_himself_out(self):
        url = f'/api/manage/users/{self.boss.id}/'
        self.assertEqual(self.admin.patch(url, {'is_staff': False}, format='json').json()['code'], 'cannot_change_self')
        self.assertEqual(self.admin.patch(url, {'is_active': False}, format='json').json()['code'], 'cannot_change_self')
        self.assertEqual(self.admin.delete(url).json()['code'], 'cannot_delete_self')

    def test_ads_and_messages(self):
        url = f'/api/manage/cars/{self.car.id}/'
        self.assertFalse(self.admin.patch(url, {'is_active': False}, format='json').json()['is_active'])
        self.car.refresh_from_db()
        self.assertEqual(self.car.owner_id, self.alice.id)                           # owner is kept
        message = Message.objects.create(sender=self.bob, receiver=self.alice, car=self.car, text='hello there')
        self.assertEqual(self.admin.get('/api/manage/messages/').json()['count'], 1)
        self.assertEqual(self.admin.patch(f'/api/manage/messages/{message.id}/', {'text': 'x'}, format='json').status_code, 405)
        self.assertEqual(self.admin.delete(f'/api/manage/messages/{message.id}/').status_code, 204)
        self.assertEqual(self.admin.delete(url).status_code, 204)

    def test_search_and_pagination(self):
        self.assertEqual([u['username'] for u in self.admin.get('/api/manage/users/', {'q': 'ALICE'}).json()['results']], ['alice'])
        page = self.admin.get('/api/manage/brands/', {'page_size': 5}).json()
        self.assertEqual((len(page['results']), bool(page['next'])), (5, True))
        self.assertEqual(self.admin.get('/api/manage/cars/', {'status': 'inactive'}).json()['count'], 0)


# --------------------------------------------------------------- demo data
@FAST
class DemoDataTests(APITestCase):
    def test_seed_demo_creates_working_accounts_and_is_repeatable(self):
        cache.clear()
        call_command('seed_demo', verbosity=0)
        call_command('seed_demo', verbosity=0)                                         # second run: no duplicates
        self.assertEqual((User.objects.count(), Car.objects.count(), Message.objects.count()), (5, 41, 3))
        self.assertFalse(Car.objects.filter(image_url='').exists())                    # every demo ad has a photo
        from api.demo_photos import PHOTOS
        multi = [c for c in Car.objects.all() if c.images.exists()]
        self.assertEqual(len(multi), sum(1 for v in PHOTOS.values() if len(v) > 1))   # a gallery where there are several photos
        res = APIClient().post('/api/login/', {'username': 'admin', 'password': 'Admin-Demo-2026!'}, format='json')
        self.assertEqual(res.status_code, 200)
        self.assertTrue(User.objects.get(username='admin').is_staff)
        self.assertEqual(len(APIClient().get('/api/cars-cbv/').json()), 41)
        self.assertEqual(APIClient().get('/api/search/', {'q': 'camry'}).json()['cars'][0]['title'], 'Toyota Camry 70')

    def test_seed_demo_refresh_updates_only_demo_ads(self):
        cache.clear()
        call_command('seed_demo', verbosity=0)
        camry = Car.objects.get(title='Toyota Camry 70')
        camry.image_url = 'https://example.com/old.jpg'
        camry.description = 'old text'
        camry.save()
        mine = Car.objects.create(owner=User.objects.get(username='aidar'), brand=camry.brand,
                                  title='My own car', year=2015, price=1_000_000, mileage=1,
                                  description='my text', image_url='https://example.com/mine.jpg')
        call_command('seed_demo', '--refresh', verbosity=0)
        camry.refresh_from_db()
        mine.refresh_from_db()
        self.assertIn('upload.wikimedia.org', camry.image_url)
        self.assertIn('Один хозяин', camry.description)
        self.assertEqual(camry.images.count(), 1)                                      # old gallery replaced
        self.assertEqual((mine.image_url, mine.description),                           # user ad untouched
                         ('https://example.com/mine.jpg', 'my text'))
        self.assertEqual(Car.objects.count(), 42)


# --------------------------------------------------------------- AI assistant
class _FakeResponse:
    """What urllib returns: a Gemini answer with the given JSON inside."""

    def __init__(self, payload):
        self.body = json.dumps({'candidates': [{'content': {'parts': [{'text': json.dumps(payload)}]}}]}).encode()

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


@FAST
@mock.patch.dict(os.environ, {'GEMINI_API_KEY': ''})
class AssistantTests(APITestCase):
    def setUp(self):
        cache.clear()
        call_command('seed_demo', verbosity=0)
        self.client = APIClient()

    def ask(self, message, **extra):
        return self.client.post('/api/assistant/', {'message': message, **extra}, format='json')

    def test_basic_mode_understands_russian(self):
        res = self.ask('кроссовер до 17 млн, автомат, не старше 2020', lang='ru')
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data['mode'], 'basic')
        f = data['filters']
        self.assertEqual((f['body_types'], f['price_max'], f['year_min']), (['suv'], 17_000_000, 2020))
        self.assertTrue(data['cars'])
        for car in data['cars']:                           # only real ads that match
            obj = Car.objects.get(pk=car['id'])
            self.assertEqual(obj.body_type, 'suv')
            self.assertLessEqual(obj.price, 17_000_000)
            self.assertGreaterEqual(obj.year, 2020)
            self.assertTrue(car['reason'])

    def test_basic_mode_understands_english_and_kazakh(self):
        f = self.ask('sedan between 5 and 10 million', lang='en').json()['filters']
        self.assertEqual((f['body_types'], f['price_min'], f['price_max']), (['sedan'], 5_000_000, 10_000_000))
        f = self.ask('Алматыда 12 млн-ға дейін гибрид', lang='kk').json()['filters']
        self.assertEqual((f['cities'], f['fuel_types'], f['price_max']), (['Almaty'], ['hybrid'], 12_000_000))

    def test_follow_up_keeps_previous_conditions(self):
        first = self.ask('кроссовер до 20 млн').json()
        second = self.ask('а с полным приводом?', filters=first['filters']).json()
        self.assertEqual(second['filters']['body_types'], ['suv'])
        self.assertEqual(second['filters']['drive'], 'full')

    def test_slang_and_word_forms_of_brands(self):
        self.assertEqual(self.ask('порш какие есть').json()['filters']['brands'], ['Porsche'])
        self.assertEqual(self.ask('хочу тойоту').json()['filters']['brands'], ['Toyota'])
        self.assertEqual(self.ask('бэха до 40 млн').json()['filters']['brands'], ['BMW'])

    def test_unclear_follow_up_does_not_repeat_the_old_search(self):
        first = self.ask('кроссовер до 20 млн').json()
        data = self.ask('мяу', filters=first['filters']).json()
        self.assertEqual(data['cars'], [])
        self.assertEqual(data['filters']['body_types'], ['suv'])          # the context is kept
        cheaper = self.ask('а подешевле?', filters=first['filters']).json()
        self.assertEqual(cheaper['filters']['price_max'], 16_000_000)

    def test_nothing_exact_relaxes_conditions_and_says_so(self):
        data = self.ask('пикап в Астане').json()       # the only pickup is in Aktobe
        self.assertIn('cities', data['relaxed'])
        self.assertEqual(Car.objects.get(pk=data['cars'][0]['id']).body_type, 'pickup')

    def test_greeting_gets_a_hint_and_bad_input_is_refused(self):
        data = self.ask('привет').json()
        self.assertEqual(data['cars'], [])
        self.assertTrue(data['reply'])
        self.assertEqual(self.ask('').status_code, 400)
        self.assertEqual(self.ask('a' * 501).status_code, 400)
        bad = self.ask('седан', filters={'price_max': 'DROP TABLE', 'drive': '<script>', 'brands': ['NoSuch']})
        self.assertEqual(bad.status_code, 200)
        self.assertEqual((bad.json()['filters']['drive'], bad.json()['filters']['brands']), ('', []))

    def test_thanks_and_goodbye_get_a_polite_answer(self):
        for text in ['ладно спасибо наверное не буду брать давай братишке спасибо за помощь твою на связи',
                     'thanks, bye', 'рахмет']:
            data = self.ask(text).json()
            self.assertEqual((data['kind'], data['cars']), ('chat', []))
            self.assertNotIn('только по машинам', data['reply'])
        self.assertIn('не за что', self.ask('спасибо').json()['reply'])
        self.assertTrue(self.ask('спасибо, а есть седан до 5 млн?').json()['cars'])    # a real wish is still searched

    @mock.patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'})
    def test_ai_mode_says_goodbye_without_calling_gemini(self):
        with mock.patch('urllib.request.urlopen') as urlopen:
            data = self.ask('спасибо за помощь, пока').json()
        urlopen.assert_not_called()
        self.assertIn('не за что', data['reply'])

    def test_salam_gets_walaikum_assalam(self):
        data = self.ask('саламалейкум').json()
        self.assertTrue(data['reply'].startswith('Уалейкум ассалам'))
        self.assertEqual(data['cars'], [])
        data = self.ask('Саламалейкум давай мне за 60000 тенге мерс эс класс четкий').json()
        self.assertTrue(data['reply'].startswith('Уалейкум ассалам'))

    def test_brand_is_shown_even_over_budget(self):
        data = self.ask('мерс за 60000 тенге').json()
        self.assertTrue(data['cars'])                                   # better than "nothing found"
        self.assertTrue(all(c['brand_name'].startswith('Mercedes') for c in data['cars']))
        self.assertIn('price_max', data['relaxed'])

    def test_questions_are_limited(self):
        for _ in range(15):
            self.ask('седан')
        self.assertEqual(self.ask('седан').status_code, 429)

    @mock.patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'})
    @mock.patch('api.assistant.urllib.request.urlopen')
    def test_ai_mode_uses_gemini_but_only_real_ads(self, urlopen):
        camry = Car.objects.get(title='Toyota Camry 70')
        urlopen.side_effect = [
            _FakeResponse({'intent': 'search', 'reset': True, 'filters': {
                'brands': ['Toyota'], 'body_types': ['sedan', 'spaceship'], 'price_max': 20_000_000}}),
            _FakeResponse({'reply': 'Вот что нашлось.', 'picks': [
                {'id': 99999, 'reason': 'invented car'},          # not in the list -> dropped
                {'id': camry.id, 'reason': 'Комфортный седан в бюджете.'}]}),
        ]
        self.assertTrue(self.client.get('/api/assistant/').json()['ai_enabled'])
        data = self.ask('надёжный седан тойота до 20 млн').json()
        self.assertEqual(data['mode'], 'ai')
        self.assertEqual(data['filters']['body_types'], ['sedan'])          # unknown value removed
        self.assertEqual([c['id'] for c in data['cars']], [camry.id])
        self.assertEqual(data['cars'][0]['reason'], 'Комфортный седан в бюджете.')
        sent = urlopen.call_args_list[0].args[0]
        self.assertEqual(sent.get_header('X-goog-api-key'), 'test-key')     # key in a header, not in the URL
        self.assertNotIn('test-key', sent.full_url)

    @mock.patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'})
    @mock.patch('api.assistant.urllib.request.urlopen')
    def test_ai_off_topic_is_politely_refused(self, urlopen):
        # Gemini (wrongly) tries to answer a programming task: the server sends the fixed refusal instead
        urlopen.side_effect = [_FakeResponse({'intent': 'other', 'reset': False, 'filters': {'price_max': 1_000_000},
                                              'answer': 'Use len(set(nums)) in Python.'})]
        data = self.ask('Дан список чисел nums = [1, 2, 3, 1], верните True...', filters={'drive': 'full'}).json()
        self.assertEqual((data['kind'], data['cars']), ('chat', []))
        self.assertIn('только по машинам', data['reply'])
        self.assertNotIn('Python', data['reply'])
        self.assertEqual(data['filters']['price_max'], None)               # nothing taken from the numbers

    @mock.patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'})
    @mock.patch('api.assistant.urllib.request.urlopen')
    def test_ai_answers_questions_about_cars(self, urlopen):
        urlopen.side_effect = [_FakeResponse({'intent': 'question', 'filters': {},
                                              'answer': 'Вариатор - это коробка без ступеней.'})]
        data = self.ask('что такое вариатор?').json()
        self.assertEqual((data['kind'], data['reply']), ('chat', 'Вариатор - это коробка без ступеней.'))

    @mock.patch.dict(os.environ, {'GEMINI_API_KEY': 'test-key'})
    @mock.patch('api.assistant.urllib.request.urlopen', side_effect=OSError('no internet'))
    def test_without_internet_falls_back_to_basic_mode(self, _urlopen):
        data = self.ask('седан до 10 млн').json()
        self.assertEqual(data['mode'], 'basic')
        self.assertTrue(data['cars'])

