"""
python manage.py seed_demo
python manage.py seed_demo --refresh

Creates demo data for a presentation on a laptop:
  * 5 accounts (an admin and four users),
  * 20 car ads with photos (old demo ads without photos get them too),
  * one conversation between the users (with an unread message).

It can be run many times: nothing is duplicated and nothing is overwritten.
With --refresh it also replaces the photos and the description of the DEMO ads
(only ads of the demo accounts with the demo titles; your own ads are never touched).
It refuses to run on the hosting (DJANGO_ENV=production), because the demo
passwords are public (they are written in README.md).
"""
from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError

from api.demo_photos import photo_urls
from api.models import Car, CarBrand, CarImage, Message, Profile

DEMO_USERS = [
    # username, email, password, is_admin, phone, city
    ('admin', 'admin@dongelek.kz', 'Admin-Demo-2026!', True, '+7 701 000 00 00', 'Astana'),
    ('aidar', 'aidar@example.kz', 'Aidar-Demo-2026!', False, '+7 701 111 22 33', 'Almaty'),
    ('dana', 'dana@example.kz', 'Dana-Demo-2026!', False, '+7 702 444 55 66', 'Astana'),
    ('timur', 'timur@example.kz', 'Timur-Demo-2026!', False, '+7 705 222 33 44', 'Karaganda'),
    ('aliya', 'aliya@example.kz', 'Aliya-Demo-2026!', False, '+7 707 555 66 77', 'Shymkent'),
]

DEMO_CARS = [
    # owner, brand, title, year, price, mileage, city, body, engine, fuel, transmission, drive,
    # description (Russian, like on a real ad site), photos (key in api/demo_photos.py)
    ('aidar', 'Toyota', 'Toyota Camry 70', 2019, 14_500_000, 62_000, 'Almaty', 'sedan', 2.5, 'petrol',
     'automatic', 'front',
     'Один хозяин с салона, полная сервисная история у официального дилера. Мотор 2.5 и АКПП работают ровно, масло не берёт. Кузов без ДТП, окрашен только задний бампер (царапина на парковке). В комплекте зимняя и летняя резина на дисках, два ключа. Торг у капота.',
     'camry'),
    ('aidar', 'Hyundai', 'Hyundai Tucson', 2021, 15_900_000, 38_000, 'Almaty', 'suv', 2.0, 'petrol',
     'automatic', 'full',
     'Машина в идеальном состоянии, обслуживалась только у дилера, все ТО по регламенту. Полный привод, панорамная крыша, подогрев всех сидений и руля, камера кругового обзора. Два ключа, родной ПТС. Небольшой торг реальному покупателю.',
     'tucson'),
    ('aidar', 'Kia', 'Kia Rio', 2017, 6_300_000, 118_000, 'Shymkent', 'sedan', 1.6, 'petrol',
     'automatic', 'front',
     'Надёжный городской седан на каждый день. Расход около 7 литров по городу, ходовая перебрана, в этом году поставил новый аккумулятор и колодки. Кондиционер работает, салон чистый, не курили. Есть мелкие сколы по кузову, всё видно на фото.',
     'rio'),
    ('dana', 'BMW', 'BMW X5 xDrive40i', 2019, 36_500_000, 46_000, 'Astana', 'suv', 3.0, 'petrol',
     'automatic', 'full',
     'Максимальная комплектация M Sport: пневмоподвеска, проекция на лобовое, Harman Kardon, массаж сидений. Один владелец, обслуживание только у официального дилера BMW, родная краска по всему кузову. Без вложений, гарантия на ЛКП. Обмен не интересует.',
     'x5'),
    ('dana', 'Lexus', 'Lexus RX 350', 2018, 24_800_000, 71_000, 'Astana', 'suv', 3.5, 'petrol',
     'automatic', 'full',
     'Lexus в комплектации F Sport, кожаный салон, вентиляция и подогрев сидений, датчики парковки спереди и сзади. Пробег реальный, все ТО вовремя, расходники поменяны недавно. Машина не требует вложений, садись и езжай. Возможна проверка на любом СТО.',
     'rx'),
    ('dana', 'Chevrolet', 'Chevrolet Cobalt', 2020, 5_400_000, 54_000, 'Karaganda', 'sedan', 1.5, 'petrol',
     'manual', 'front',
     'Простой и неубиваемый седан, отличный вариант как первая машина. Механика, расход около 6,5 литров, запчасти дешёвые и есть в любом городе. Документы в порядке, один хозяин. Кондиционер есть, большой багажник.',
     'cobalt'),
    ('timur', 'Toyota', 'Toyota Land Cruiser Prado 150', 2018, 23_900_000, 98_000, 'Karaganda', 'suv', 2.7, 'petrol',
     'automatic', 'full',
     'Настоящий внедорожник для любой погоды и дороги. Семь мест, фаркоп, новая всесезонная резина. Обслуживался вовремя, рама и днище без ржавчины, блокировка дифференциала работает. Ездил в основном по трассе Караганда – Астана.',
     'prado'),
    ('timur', 'Hyundai', 'Hyundai Elantra', 2021, 9_800_000, 41_000, 'Karaganda', 'sedan', 2.0, 'petrol',
     'automatic', 'front',
     'Экономичный и комфортный седан нового кузова. Apple CarPlay и Android Auto, камера заднего вида, подогрев руля, бесключевой доступ. Сервисная книжка с отметками дилера. Не бит, не крашен, подходит под кредит.',
     'elantra'),
    ('timur', 'Mitsubishi', 'Mitsubishi L200', 2019, 13_200_000, 87_000, 'Aktobe', 'pickup', 2.4, 'diesel',
     'manual', 'full',
     'Рабочий пикап с кунгом на кузове. Дизель 2.4 тянет отлично, расход около 9 литров по трассе. Полный привод с понижающей передачей, ржавчины нет. Готов к дальним поездкам и работе, в комплекте зимняя резина.',
     'l200'),
    ('timur', 'Lada (VAZ)', 'Lada Granta', 2019, 3_600_000, 72_000, 'Pavlodar', 'sedan', 1.6, 'petrol',
     'manual', 'front',
     'Дешёвая в содержании машина, ремонт в любом гараже за копейки. Кондиционер, электростеклоподъёмники, новые тормозные колодки и диски. Хороший вариант для студента или под такси. Вложений не требует.',
     'granta'),
    ('timur', 'Tesla', 'Tesla Model 3 Long Range', 2021, 17_500_000, 35_000, 'Almaty', 'sedan', None, 'electric',
     'automatic', 'full',
     'Электромобиль, около 500 км на одной зарядке, полный привод (два мотора). Автопилот, стеклянная крыша, премиум-аудио. Батарея держит заряд без потерь, в комплекте домашняя зарядная станция. Растаможена, учёт в РК.',
     'model3'),
    ('aliya', 'Kia', 'Kia Sportage', 2022, 16_400_000, 24_000, 'Shymkent', 'suv', 2.0, 'petrol',
     'automatic', 'full',
     'Практически новый кроссовер, ещё на заводской гарантии. Большой изогнутый экран, подогрев руля и сидений, адаптивный круиз. Полный привод, пробег только по городу. Отличная семейная машина, продаю в связи с переездом.',
     'sportage'),
    ('aliya', 'Volkswagen', 'Volkswagen Polo', 2020, 7_200_000, 58_000, 'Almaty', 'sedan', 1.6, 'petrol',
     'automatic', 'front',
     'Аккуратный городской седан от одного владельца, ни разу не был в ДТП. Большой багажник, низкий расход, обслуживался у официального дилера VW. Зимой заводится без проблем. Салон в отличном состоянии.',
     'polo'),
    ('aliya', 'Toyota', 'Toyota RAV4', 2020, 16_900_000, 49_000, 'Astana', 'suv', 2.5, 'hybrid',
     'cvt', 'full',
     'Гибрид: в городе расходует около 6 литров на 100 км. Полный привод, адаптивный круиз-контроль, система удержания в полосе. Полная история обслуживания у дилера Toyota. Не бита, не крашена, без вложений.',
     'rav4'),
    ('aliya', 'Kia', 'Kia Carnival', 2021, 21_500_000, 52_000, 'Astana', 'minivan', 2.2, 'diesel',
     'automatic', 'front',
     'Просторный минивэн на 8 мест, электрические сдвижные двери, три зоны климата. Дизель 2.2 экономичный и тяговитый. Идеален для большой семьи и дальних поездок. Обслуживание у дилера, салон чистый, детские кресла в подарок.',
     'carnival'),
    ('dana', 'Mercedes', 'Mercedes-Benz E 200', 2018, 19_800_000, 83_000, 'Astana', 'sedan', 2.0, 'petrol',
     'automatic', 'rear',
     'Комфорт бизнес-класса: LED-фары, контурная подсветка салона, кожа, электрорегулировки сидений с памятью. Обслуживался у официального дилера Mercedes-Benz, сервисная история есть. Без ДТП, состояние отличное.',
     'eclass'),
    ('dana', 'Nissan', 'Nissan X-Trail', 2017, 10_500_000, 104_000, 'Ust-Kamenogorsk', 'suv', 2.5, 'petrol',
     'cvt', 'full',
     'Надёжный полноприводный кроссовер, отлично чувствует себя в горах и зимой. Вариатор обслужен, масло поменяно. Высокий клиренс, большой багажник. Есть небольшие следы эксплуатации, техническое состояние отличное.',
     'xtrail'),
    ('aidar', 'Hyundai', 'Hyundai Sonata', 2020, 12_300_000, 67_000, 'Almaty', 'sedan', 2.5, 'petrol',
     'automatic', 'front',
     'Современный дизайн, цифровая приборная панель, вентиляция передних сидений, большой экран мультимедиа. Мотор 2.5 и автомат без нареканий. Машина не была в ДТП, обслуживалась вовремя. Торг уместен.',
     'sonata'),
    ('aidar', 'Skoda', 'Skoda Octavia', 2021, 11_200_000, 39_000, 'Atyrau', 'hatchback', 1.4, 'petrol',
     'robot', 'front',
     'Практичный лифтбек с огромным багажником (600 л). Экономичный турбомотор 1.4 и робот DSG, расход около 6 литров. Виртуальная приборная панель, климат-контроль. Ухоженная, в салоне не курили.',
     'octavia'),
    ('aidar', 'Toyota', 'Toyota Prius', 2016, 8_400_000, 131_000, 'Almaty', 'hatchback', 1.8, 'hybrid',
     'cvt', 'front',
     'Гибрид, расход около 4 литров на 100 км. Отличный вариант для такси или ежедневных поездок по городу. Гибридная батарея проверена на диагностике, состояние хорошее. Пробег большой, но машина ухоженная.',
     'prius'),
]


def add_photos(car, key):
    """Gives a car its demo photos, but only if it has no photos yet."""
    urls = photo_urls(key)
    if not urls:
        return False
    changed = False
    if not car.image_url:
        car.image_url = urls[0]
        car.save(update_fields=['image_url'])
        changed = True
    if not car.images.exists():
        CarImage.objects.bulk_create(
            CarImage(car=car, url=url, position=i) for i, url in enumerate(urls[1:]))
        changed = True
    return changed


def refresh_car(car, key, description):
    """Replaces the photos and the description of a demo ad with the current ones."""
    urls = photo_urls(key)
    if urls:
        car.image_url = urls[0]
        car.images.all().delete()
        CarImage.objects.bulk_create(
            CarImage(car=car, url=url, position=i) for i, url in enumerate(urls[1:]))
    car.description = description
    car.save(update_fields=['image_url', 'description'])


class Command(BaseCommand):
    help = 'Creates demo accounts, car ads and a conversation (safe to run many times).'

    def add_arguments(self, parser):
        parser.add_argument('--refresh', action='store_true',
                            help='Replace photos and descriptions of the demo ads with the current ones.')

    def handle(self, *args, **options):
        refresh = options.get('refresh', False)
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
        photo_cars = 0
        cars = {}
        for (owner, brand_name, title, year, price, mileage, city, body, engine, fuel,
             transmission, drive, description, photos) in DEMO_CARS:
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
            if refresh:
                refresh_car(car, photos, description)
                photo_cars += 1
            elif add_photos(car, photos):
                photo_cars += 1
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
            f'Created: {created_users} accounts, {created_cars} ads, {created_messages} messages; '
            + (f'photos and descriptions refreshed in {photo_cars} ads.' if refresh
               else f'photos added to {photo_cars} ads.')))
        self.stdout.write(f'In database: {User.objects.count()} users, {Car.objects.count()} ads, '
                          f'{CarBrand.objects.count()} brands.')
