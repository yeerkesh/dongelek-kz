"""
python manage.py seed_demo
python manage.py seed_demo --refresh

Creates demo data for a presentation on a laptop:
  * 5 accounts (an admin and four users),
  * 41 car ads with photos (21 of them photographed in Kazakhstan) (old demo ads without photos get them too),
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
    # ---- 21 more ads, photographed in Kazakhstan, from 850 000 ₸ to 52 000 000 ₸ ----
    ('timur', 'Moskvich', 'Москвич-2140', 1983, 950_000, 164_000, 'Almaty', 'sedan', 1.5, 'petrol',
     'manual', 'rear',
     'Москвич в родном красном цвете, на ходу и на учёте. Мотор заводится с пол-оборота, коробка переключается чётко, кузов недавно обработан от ржавчины. Отличный вариант для дачи или как ретро для души. Есть запчасти в подарок: фары, колодки, ремень.',
     'm2140'),
    ('timur', 'UAZ', 'УАЗ-469', 1989, 2_300_000, 210_000, 'Karaganda', 'suv', 2.4, 'petrol',
     'manual', 'full',
     'Легендарный «козлик» для охоты, рыбалки и бездорожья. Мосты и раздатка в порядке, полный привод включается без проблем. Новый тент, сиденья перешиты. Требует мелочей по электрике, всё честно покажу на месте. Торг у капота.',
     'uaz'),
    ('aliya', 'Lada (VAZ)', 'ВАЗ-2106', 1996, 850_000, 187_000, 'Taraz', 'sedan', 1.6, 'petrol',
     'manual', 'rear',
     'Шестёрка на каждый день, ремонт в любом гараже за копейки. Карбюратор настроен, заводится зимой, печка греет хорошо. Кузов крепкий, родной голубой цвет. Документы в порядке, один хозяин последние 12 лет.',
     'vaz2106'),
    ('aidar', 'Ravon', 'Ravon R4', 2019, 4_600_000, 76_000, 'Almaty', 'sedan', 1.5, 'petrol',
     'automatic', 'front',
     'Экономичный седан на автомате, расход около 7 литров по городу. Обслуживание дешёвое, запчасти есть везде. Кондиционер, электропакет, магнитола с Bluetooth. Не такси, ездила жена на работу и обратно.',
     'r4'),
    ('timur', 'Lada (VAZ)', 'Lada 4x4 (Нива)', 2021, 5_300_000, 48_000, 'Almaty', 'suv', 1.7, 'petrol',
     'manual', 'full',
     'Нива для гор и дачи, честный полный привод с понижайкой. Заводская краска, без ДТП, днище обработано. Стоит защита картера и фаркоп. Отлично едет по снегу, проверял на Медеу и Кок-Жайляу.',
     'niva'),
    ('dana', 'Lada (VAZ)', 'Lada Vesta SW Cross', 2022, 7_400_000, 36_000, 'Almaty', 'wagon', 1.6, 'petrol',
     'manual', 'front',
     'Универсал с увеличенным клиренсом, большой багажник для семьи. Мультимедиа с навигацией, камера заднего вида, подогрев сидений и лобового стекла. На гарантии, ТО у официального дилера. Один хозяин.',
     'vesta'),
    ('aliya', 'Geely', 'Geely Emgrand', 2023, 7_900_000, 22_000, 'Astana', 'sedan', 1.5, 'petrol',
     'cvt', 'front',
     'Почти новый седан, ещё на заводской гарантии. Большой экран, камера, климат-контроль, бесключевой доступ. Вариатор работает плавно, расход около 6,5 литров. Продаю, потому что взял кроссовер.',
     'emgrand'),
    ('aliya', 'Kia', 'Kia Seltos', 2021, 10_900_000, 41_000, 'Almaty', 'suv', 2.0, 'petrol',
     'cvt', 'front',
     'Компактный кроссовер в комплектации Prestige: светодиодные фары, подогрев руля и сидений, камера, круиз. Клиренс отличный для города и трассы. Обслуживание по регламенту, не бит, не крашен.',
     'seltos'),
    ('aidar', 'Changan', 'Changan CS55 Plus', 2023, 10_500_000, 19_000, 'Almaty', 'suv', 1.5, 'petrol',
     'robot', 'front',
     'Турбомотор 1.5 и робот, машина бодрая и экономичная. Два больших экрана, камера 360, электропривод багажника, панорамная крыша. На гарантии, все ТО у дилера, в салоне не курили.',
     'cs55'),
    ('timur', 'Chevrolet', 'Chevrolet Trailblazer', 2017, 12_800_000, 112_000, 'Almaty', 'suv', 2.8, 'diesel',
     'automatic', 'full',
     'Рамный внедорожник на 7 мест, дизель 2.8 тянет как трактор, а ест около 10 литров. Полный привод с понижайкой, фаркоп, новая резина AT. Годится и для семьи, и для поездок в горы. Обслуживался вовремя.',
     'trailblazer'),
    ('dana', 'BYD', 'BYD Song Plus EV', 2023, 13_900_000, 27_000, 'Almaty', 'suv', None, 'electric',
     'automatic', 'front',
     'Электрокроссовер, около 500 км на одной зарядке. Быстрая зарядка до 80% примерно за полчаса, дома заряжаю от розетки. Вентиляция сидений, большой поворотный экран, камера 360. Растаможен, учёт в РК.',
     'song'),
    ('aidar', 'Zeekr', 'Zeekr X', 2024, 15_800_000, 12_000, 'Almaty', 'suv', None, 'electric',
     'automatic', 'full',
     'Компактный премиальный электрокроссовер в редком зелёном цвете. Два мотора и полный привод, разгон до сотни меньше 4 секунд. Безрамочные двери, звук Yamaha, проекция. Пробег маленький, как новый.',
     'zeekrx'),
    ('timur', 'Mitsubishi', 'Mitsubishi Pajero', 2014, 11_500_000, 156_000, 'Almaty', 'suv', 3.0, 'petrol',
     'automatic', 'full',
     'Pajero 4-го поколения, надёжный японский внедорожник. Super Select 4WD, блокировка заднего дифференциала, кожаный салон. Ездил на Капчагай и в горы, всё работает как надо. Ржавчины нет, вложений не требует.',
     'pajero'),
    ('aliya', 'Toyota', 'Toyota Highlander', 2021, 22_500_000, 44_000, 'Astana', 'suv', 3.5, 'petrol',
     'automatic', 'full',
     'Семейный кроссовер на 7 мест, официальный, куплен в Тойота Центр Астана. Полный привод, кожа, вентиляция сидений, JBL, камера 360. Все ТО у дилера, состояние нового автомобиля.',
     'highlander'),
    ('dana', 'Tesla', 'Tesla Model Y Long Range', 2022, 19_900_000, 31_000, 'Almaty', 'suv', None, 'electric',
     'automatic', 'full',
     'Электромобиль с запасом хода около 500 км. Два мотора, полный привод, автопилот, стеклянная крыша. Зимой батарея подогревается по приложению, в мороз проблем нет. Растаможена, учёт в РК.',
     'modely'),
    ('dana', 'Li Auto', 'Li L9 Max', 2024, 31_500_000, 15_000, 'Almaty', 'suv', 1.5, 'hybrid',
     'automatic', 'full',
     'Флагманский шестиместный кроссовер с запасом хода больше 1000 км (электро плюс бензиновый генератор). Пять экранов, холодильник, массаж всех сидений, пневмоподвеска. Пробег маленький, как новая.',
     'lil9'),
    ('timur', 'Tank', 'Tank 500', 2024, 29_900_000, 18_000, 'Astana', 'suv', 2.0, 'hybrid',
     'automatic', 'full',
     'Рамный внедорожник премиум-класса, гибрид. Семь мест, кожаный салон с массажем, блокировки, 360-камера с «прозрачным капотом». Официальный, на гарантии. Белый цвет, без единого скола.',
     'tank500'),
    ('aidar', 'Toyota', 'Toyota Land Cruiser Prado 250', 2024, 38_500_000, 9_000, 'Astana', 'suv', 2.4, 'petrol',
     'automatic', 'full',
     'Новый Prado 250 в белом цвете, официальный из Тойота Центр. Турбомотор 2.4, полный привод с блокировкой, 7 мест. Пробег 9 тысяч, все ТО у дилера, на гарантии. Обмен не предлагать.',
     'prado250'),
    ('aliya', 'Kia', 'Kia K9', 2019, 24_000_000, 58_000, 'Astana', 'sedan', 3.8, 'petrol',
     'automatic', 'rear',
     'Флагманский седан Kia, бизнес-класс за разумные деньги. Мягкая подвеска, массаж и вентиляция сидений, задние кресла с электрорегулировкой, Lexicon. Один владелец, всё обслуживание у дилера.',
     'k9'),
    ('dana', 'Porsche', 'Porsche 911 Carrera', 2017, 52_000_000, 27_000, 'Almaty', 'coupe', 3.0, 'petrol',
     'robot', 'rear',
     'Яркий жёлтый 911 Carrera (991.2), битурбо 3.0 на 370 л.с. и коробка PDK. Спортивный выхлоп, Sport Chrono, хранится в тёплом паркинге, зимой не ездил. Полная история у официального дилера Porsche.',
     'p911'),
    ('aidar', 'Bentley', 'Bentley Continental Flying Spur', 2010, 16_500_000, 98_000, 'Almaty', 'sedan', 6.0, 'petrol',
     'automatic', 'full',
     'Британская классика: W12 6.0 битурбо, полный привод, салон из кожи и дерева ручной работы. Машина обслужена, пневмоподвеска работает. Для ценителей, редкий экземпляр в Казахстане.',
     'bentley'),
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
