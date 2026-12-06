"""Photos for the demo ads (used by `python manage.py seed_demo`).

Every ad shows photos of ONE real car (one photographer, one photo session).
All photos are from Wikimedia Commons under free licences (CC0, CC BY, CC BY-SA).
The site loads them by link, nothing is copied into the project.
The authors and licences are listed in docs/PHOTO_CREDITS.md.
"""

_BASE = 'https://upload.wikimedia.org/wikipedia/commons/'


def _url(path):
    """'e/e1/File.jpg' -> link to the 1280px version of the file.
    'FULL:e/e1/File.jpg' -> the original file (it is smaller than 1280px)."""
    if path.startswith('FULL:'):
        return _BASE + path[5:]
    name = path.rsplit('/', 1)[1]
    return f'{_BASE}thumb/{path}/1280px-{name}'


# key -> list of (path on Commons, licence, author); the first photo is the main one
PHOTOS = {
    'camry': [
        ('7/76/2020_Toyota_Camry_S-Edition_front.jpg', 'CC0', 'Throwawayacc222'),
        ('d/d8/2020_Toyota_Camry_S-Edition_rear.jpg', 'CC0', 'Throwawayacc222'),
    ],
    'tucson': [
        ('0/09/HYUNDAI_TUCSON_%28NX4%29_China_%283%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
        ('e/e0/HYUNDAI_TUCSON_%28NX4%29_China_%284%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
        ('f/f2/HYUNDAI_TUCSON_%28NX4%29_China_%285%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
    ],
    'rio': [
        ('a/a2/Kia_Rio_sedan_%28Russia%29_%28Front%29_%28cropped%29.jpg', 'CC BY-SA 4.0', 'Peterolthof'),
        ('9/9c/Kia_Rio_sedan_%28Russia%29_%28Back%29.jpg', 'CC BY-SA 4.0', 'Peterolthof'),
    ],
    'x5': [
        ('4/4d/BMW_G05_LCI_X5_xDrive40i_M_Sport_Carbon_Black_Metallic_%283%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('8/89/BMW_G05_LCI_X5_xDrive40i_M_Sport_Carbon_Black_Metallic_%286%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('9/9d/BMW_G05_LCI_X5_xDrive40i_M_Sport_Carbon_Black_Metallic_%2813%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
    ],
    'rx': [
        ('4/45/2018_Lexus_RX_350_F_Sport_in_Sonic_Titanium%2C_front_left.jpg', 'CC BY-SA 4.0', 'Ethan Llamas'),
        ('3/37/2018_Lexus_RX_350_F_Sport_in_Sonic_Titanium%2C_rear_left.jpg', 'CC BY-SA 4.0', 'Ethan Llamas'),
    ],
    'cobalt': [
        ('5/57/2017_Ravon_R4_front.jpg', 'CC0', 'Throwawayacc222'),
        ('2/2e/2017_Ravon_R4_rear.jpg', 'CC0', 'Throwawayacc222'),
    ],
    'prado': [
        ('d/d9/Toyota_Land_Cruiser_Prado_J150_3.0_VX_2022_%281%29.jpg', 'CC BY-SA 4.0', 'Ethan Llamas'),
        ('0/03/Toyota_Land_Cruiser_Prado_J150_3.0_VX_2022_%282%29.jpg', 'CC BY-SA 4.0', 'Ethan Llamas'),
    ],
    'elantra': [
        ('2/22/HYUNDAI_ELANTRA_CN7_China_%284%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
        ('4/4d/HYUNDAI_ELANTRA_CN7_China_%287%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
        ('3/30/HYUNDAI_ELANTRA_CN7_China_%286%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
        ('6/60/HYUNDAI_ELANTRA_CN7_China_%285%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
    ],
    'sportage': [
        ('c/cc/Kia_Sportage_NQ5_PE_Wolf_Grey_%281%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('c/cf/Kia_Sportage_NQ5_PE_Wolf_Grey_%282%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('3/3c/Kia_Sportage_NQ5_PE_Wolf_Grey_%283%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('6/69/Kia_Sportage_NQ5_PE_Wolf_Grey_%284%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
    ],
    'polo': [
        ('FULL:9/97/Volkswagen_Polo_sedan_2020_%28Russia%2C_front_view_1%29.png', 'CC BY 3.0', 'Autolife'),
        ('d/d4/Volkswagen_Polo_sedan_2020_%28Russia%2C_front_view_3%29.png', 'CC BY 3.0', 'Autolife'),
        ('6/6a/Volkswagen_Polo_sedan_2020_%28Russia%2C_rear_view%29.png', 'CC BY 3.0', 'Autolife'),
    ],
    'eclass': [
        ('c/c9/2017_Mercedes-Benz_E_200_%28W_213%29_sedan_%282017-11-28%29_01.jpg', 'CC BY-SA 4.0', 'EurovisionNim'),
        ('c/c8/2017_Mercedes-Benz_E_200_%28W_213%29_sedan_%282017-11-28%29_02.jpg', 'CC BY-SA 4.0', 'EurovisionNim'),
    ],
    'rav4': [
        ('a/ac/2019_Toyota_RAV4_Excel_Hybrid_CVT_2.5_Front.jpg', 'CC BY-SA 4.0', 'Vauxford'),
        ('b/b5/2019_Toyota_RAV4_Excel_Hybrid_CVT_2.5_Rear.jpg', 'CC BY-SA 4.0', 'Vauxford'),
    ],
    'granta': [
        ('FULL:5/56/2021_Lada_Granta_Drive_Active_white_front.jpg', 'CC0', 'Throwawayacc222'),
        ('FULL:c/cc/2021_Lada_Granta_Drive_Active_white_rear.jpg', 'CC0', 'Throwawayacc222'),
    ],
    'xtrail': [
        ('f/f6/Nissan_Rogue_2017_CUV_Hybrid_Front.jpg', 'CC BY-SA 3.0', 'Alistair Fernandez'),
        ('c/cf/Nissan_Rogue_2017_CUV_Hybrid_Side_Front.jpg', 'CC BY-SA 3.0', 'Alistair Fernandez'),
        ('e/eb/Nissan_Rogue_2017_CUV_Hybrid_Back.jpg', 'CC BY-SA 3.0', 'Alistair Fernandez'),
    ],
    'sonata': [
        ('4/48/HYUNDAI_SONATA_DN8_China_%281%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
        ('1/1d/HYUNDAI_SONATA_DN8_China_%282%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
        ('2/24/HYUNDAI_SONATA_DN8_China_%283%29.jpg', 'CC BY-SA 4.0', 'Dinkun Chen'),
    ],
    'octavia': [
        ('3/35/Skoda_Octavia_IV_liftback_1.jpg', 'CC BY-SA 4.0', 'Mike-fiesta'),
        ('6/62/Skoda_Octavia_IV_liftback_2.jpg', 'CC BY-SA 4.0', 'Mike-fiesta'),
        ('7/76/Skoda_Octavia_IV_liftback_3.jpg', 'CC BY-SA 4.0', 'Mike-fiesta'),
        ('f/ff/Skoda_Octavia_IV_interior.jpg', 'CC BY-SA 4.0', 'Mike-fiesta'),
    ],
    'model3': [
        ('1/19/Tesla_Model_3_with_custom_wheels_-_02.jpg', 'CC BY-SA 4.0', 'Oleg Yunakov'),
        ('7/7c/Tesla_Model_3_with_custom_wheels_-_01.jpg', 'CC BY-SA 4.0', 'Oleg Yunakov'),
        ('8/8f/Tesla_Model_3_with_custom_wheels_-_03.jpg', 'CC BY-SA 4.0', 'Oleg Yunakov'),
    ],
    'prius': [
        ('c/c3/Toyota_Prius_XW50_Silver_Metallic_%285%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('a/a3/Toyota_Prius_XW50_Silver_Metallic_%287%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('6/6c/Toyota_Prius_XW50_Silver_Metallic_%289%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('7/73/Toyota_Prius_XW50_Silver_Metallic_%2811%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
    ],
    'l200': [
        ('9/91/Mitsubishi_L200_%282019%29_DSC_9302.jpg', 'CC BY-SA 4.0', 'Alexander Migl'),
        ('0/05/Mitsubishi_L200_%282019%29_DSC_9304.jpg', 'CC BY-SA 4.0', 'Alexander Migl'),
    ],
    'carnival': [
        ('2/2e/Kia_Carnival_KA4_grey_%281%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('8/82/Kia_Carnival_KA4_grey_%282%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
        ('1/19/Kia_Carnival_KA4_grey_%283%29.jpg', 'CC BY-SA 4.0', 'Damian B Oh'),
    ],
}


def photo_urls(key):
    """All photo links of one car, the main one first."""
    return [_url(path) for path, _licence, _author in PHOTOS.get(key, [])]
