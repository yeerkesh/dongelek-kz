"""
python manage.py seed_demo

Creates demo data for a presentation on a laptop:
  * 3 accounts (an admin and two users),
  * 6 car ads from the two users,
  * one conversation between the users (with an unread message).

It can be run many times: nothing is duplicated and nothing is overwritten.
It refuses to run on the hosting (DJANGO_ENV=production), because the demo
passwords are public (they are written in README.md).
"""
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from api.models import Car, CarBrand, Message, Profile

DEMO_USERS = [
    # username, email, password, is_admin, phone, city
    ('admin', 'admin@dongelek.kz', 'Admin-Demo-2026!', True, '+7 701 000 00 00', 'Astana'),
    ('aidar', 'aidar@example.kz', 'Aidar-Demo-2026!', False, '+7 701 111 22 33', 'Almaty'),
    ('dana', 'dana@example.kz', 'Dana-Demo-2026!', False, '+7 702 444 55 66', 'Astana'),
]

DEMO_CARS = [
    # owner, brand, title, year, price, mileage, city, body, engine, fuel, transmission, drive, description
    ('aidar', 'Toyota', 'Toyota Camry 70', 2019, 14_500_000, 62_000, 'Almaty', 'sedan', 2.5, 'petrol',
     'automatic', 'front', 'One owner, full service history, no accidents. Winter and summer tyres included.'),
    ('aidar', 'Hyundai', 'Hyundai Tucson', 2021, 15_900_000, 38_000, 'Almaty', 'suv', 2.0, 'petrol',
     'automatic', 'full', 'Dealer maintenance, two keys, panoramic roof. Price is slightly negotiable.'),
    ('aidar', 'Kia', 'Kia Rio', 2017, 6_300_000, 118_000, 'Shymkent', 'sedan', 1.6, 'petrol',
     'automatic', 'front', 'Reliable city car, economical, air conditioning, new battery this year.'),
    ('dana', 'BMW', 'BMW X5 xDrive40i', 2019, 36_500_000, 46_000, 'Astana', 'suv', 3.0, 'petrol',
     'automatic', 'full', 'Rich equipment, serviced at the official dealer, original paint, one owner.'),
    ('dana', 'Lexus', 'Lexus RX 350', 2018, 24_800_000, 71_000, 'Astana', 'suv', 3.5, 'petrol',
     'automatic', 'full', 'Leather interior, heated seats, parking sensors, no investments needed.'),
    ('dana', 'Chevrolet', 'Chevrolet Cobalt', 2020, 5_400_000, 54_000, 'Karaganda', 'sedan', 1.5, 'petrol',
     'manual', 'front', 'Simple and cheap to maintain, a good first car, documents in order.'),
]


class Command(BaseCommand):
    help = 'Creates demo accounts, car ads and a conversation (safe to run many times).'

    def handle(self, *args, **options):
        if getattr(settings, 'IS_PRODUCTION', False):
            raise CommandError('seed_demo creates accounts with PUBLIC passwords. '
                               'It must not be used with DJANGO_ENV=production.')

        users = {}
        created_users = 0
        for username, email, password, is_admin, phone, city in DEMO_USERS:
            user = User.objects.filter(username__iexact=username).first()
            if user is None:
                user = User.objects.create_user(username=username, email=email, password=password)
                created_users += 1
            if is_admin and not (user.is_staff and user.is_superuser):
                user.is_staff = True
                user.is_superuser = True
                user.save()
            profile, _ = Profile.objects.get_or_create(user=user)
            if not profile.phone and not profile.city:
                profile.phone, profile.city = phone, city
                profile.save()
            users[username] = user

        created_cars = 0
        cars = {}
        for (owner, brand_name, title, year, price, mileage, city, body, engine, fuel,
             transmission, drive, description) in DEMO_CARS:
            brand = CarBrand.objects.filter(name__iexact=brand_name).first() \
                or CarBrand.objects.create(name=brand_name)
            car = Car.objects.filter(owner=users[owner], title=title).first()
            if car is None:
                car = Car.objects.create(
                    owner=users[owner], brand=brand, title=title, year=year, price=price,
                    mileage=mileage, city=city, body_type=body, engine_volume=engine,
                    fuel_type=fuel, transmission=transmission, drive=drive,
                    description=description, is_active=True,
                )
                created_cars += 1
            cars[title] = car

        created_messages = 0
        camry = cars['Toyota Camry 70']
        if not Message.objects.filter(car=camry).exists():
            Message.objects.create(sender=users['dana'], receiver=users['aidar'], car=camry,
                                   text='Hello! Is the Camry still available? Can we meet on Saturday?')
            Message.objects.create(sender=users['aidar'], receiver=users['dana'], car=camry,
                                   text='Hi! Yes, it is available. Saturday at 12:00 works for me.', is_read=True)
            Message.objects.create(sender=users['dana'], receiver=users['aidar'], car=camry,
                                   text='Great, see you then. What is the last price?')
            created_messages = 3

        self.stdout.write(self.style.SUCCESS(
            f'Created: {created_users} accounts, {created_cars} ads, {created_messages} messages.'))
        self.stdout.write(f'In database: {User.objects.count()} users, {Car.objects.count()} ads, '
                          f'{CarBrand.objects.count()} brands.')
