from django.db import migrations

SLIDES = [
    {
        "title": "Renew your expired passport online",
        "text": "Apply from home, upload your documents and pay securely. Visit the office once for biometrics.",
        "static_image": "img/slides/passport.svg",
        "image_alt": "A green Zimbabwean passport beside a smartphone showing an approved application",
        "cta_label": "Start your application",
        "cta_url": "/apply/",
    },
    {
        "title": "Track every step, any time",
        "text": "See when your application is reviewed, when biometrics is booked and when your passport is ready.",
        "static_image": "img/slides/falls.svg",
        "image_alt": "Illustration of the Victoria Falls at sunrise",
        "cta_label": "Track an application",
        "cta_url": "/track/",
    },
    {
        "title": "Know what to bring before you start",
        "text": "Check the documents, photo rules, fees and passport offices in one place.",
        "static_image": "img/slides/heritage.svg",
        "image_alt": "Illustration of the stone walls of Great Zimbabwe",
        "cta_label": "Requirements & fees",
        "cta_url": "/requirements/",
    },
    {
        "title": "Secure online payments coming soon",
        "text": "Pay your renewal fee online through our banking partner, straight from your account dashboard.",
        "static_image": "img/slides/secure.svg",
        "image_alt": "Illustration of a padlock over a payment card",
        "cta_label": "Create an account",
        "cta_url": "/account/signup/",
    },
]

NOTICES = [
    ("New online renewal service", "Citizens with an expired passport can now apply online and track progress from their account.", "info"),
    ("Bring your original documents", "Please bring your original expired passport and national ID to your biometrics appointment. Copies are not accepted.", "warning"),
]

PAGES = [
    ("about", "About this service",
     "Why we built an online passport renewal service.",
     "This portal lets Zimbabwean citizens renew an expired passport without queuing to collect and submit forms.\n\n"
     "## What you can do online\n\n"
     "Create an account, complete your application, upload your documents, pay the fee and track progress.\n\n"
     "## What still happens in person\n\n"
     "You visit your chosen passport office once for biometrics (fingerprints and a live photo) and again to collect your new passport.\n\n"
     "## Prototype notice\n\n"
     "This is a prototype and not an official government service. Fees and processing times are placeholders."),
    ("privacy", "Privacy notice",
     "How we collect, use and protect your personal information.",
     "We collect only the information needed to process your passport renewal: your identity details, contact details, your expired passport details and the documents you upload.\n\n"
     "## Who can see your information\n\n"
     "Only you and authorised passport officers. Uploaded documents are never publicly accessible and are served only after checking who is asking.\n\n"
     "## How long we keep it\n\n"
     "Applications are kept for as long as the law requires for passport records.\n\n"
     "## Your rights\n\n"
     "You can view and correct your account details at any time from your profile. Contact your passport office for other requests."),
    ("accessibility", "Accessibility",
     "Our commitment to making this service usable by everyone.",
     "We aim for this service to meet the Web Content Accessibility Guidelines (WCAG) 2.2 level AA.\n\n"
     "The site works with keyboard only, screen readers and zoom up to 400%. It respects your device's reduced-motion and dark mode settings.\n\n"
     "## Reporting a problem\n\n"
     "If you find something hard to use, please tell your nearest passport office so we can fix it."),
    ("terms", "Terms of use",
     "The rules for using this service.",
     "You must give true and complete information. Giving false information on a passport application is an offence.\n\n"
     "Keep your password secret and sign out on shared computers. You are responsible for activity on your account.\n\n"
     "Fees paid are for processing your application and are not refunded if the application is rejected because of false information."),
]

FAQS = [
    ("Who can use this service?", "Zimbabwean citizens whose passport has already expired and is still in their possession. Lost or stolen passports must be replaced in person."),
    ("Do I need an account?", "Yes. An account keeps your application and documents private, lets you pay online and shows your progress in one place."),
    ("How much does it cost?", "Ordinary US$120, Express US$220, Emergency US$318. These are placeholder figures; confirm the current fee with your passport office."),
    ("How long does it take?", "Ordinary about 6 weeks, Express about 2 weeks and Emergency about 3 working days after biometrics."),
    ("Can I pay online?", "Online payment is being connected with our banking partner. Until then you can use the test payment flow, or pay at the office during biometrics."),
    ("What photo should I upload?", "A recent colour photo with a plain light background, facing the camera, with no hat, sunglasses or filters. JPG or PNG under 5 MB."),
]


def seed(apps, schema_editor):
    CarouselSlide = apps.get_model("core", "CarouselSlide")
    Notice = apps.get_model("core", "Notice")
    Page = apps.get_model("core", "Page")
    FaqItem = apps.get_model("core", "FaqItem")
    for i, s in enumerate(SLIDES):
        CarouselSlide.objects.create(order=i, **s)
    for title, body, level in NOTICES:
        Notice.objects.create(title=title, body=body, level=level)
    for slug, title, summary, body in PAGES:
        Page.objects.get_or_create(slug=slug, defaults={"title": title, "summary": summary, "body": body})
    for i, (q, a) in enumerate(FAQS):
        FaqItem.objects.create(question=q, answer=a, order=i)


def unseed(apps, schema_editor):
    for model in ("CarouselSlide", "Notice", "Page", "FaqItem"):
        apps.get_model("core", model).objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
