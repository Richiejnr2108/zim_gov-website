from django.db import migrations

# New wording/pictures for the travel.state.gov-style hero. Matched by the old
# built-in image so slides staff have already edited/uploaded are left alone.
UPDATES = {
    "img/slides/passport.svg": {
        "title": "Renew Your Zimbabwean Passport",
        "text": "Apply online to replace a passport that has expired. Find out the steps to follow, "
                "the documents and fees, and help available for special circumstances.",
        "static_image": "img/slides/hero-passport.svg",
        "image_alt": "A Zimbabwean passport and application form beside the national flag",
        "cta_label": "Start your renewal",
    },
    "img/slides/falls.svg": {
        "title": "Track Your Application Online",
        "text": "Follow every step — review, biometrics, printing and collection — from your account or with your reference number.",
    },
    "img/slides/heritage.svg": {
        "title": "Know What to Bring",
        "text": "Check the documents, photo rules, fees and passport offices before you start.",
    },
    "img/slides/secure.svg": {
        "title": "Pay Your Fee Securely Online",
        "text": "Pay the renewal fee from your account dashboard as soon as you submit your application.",
        "cta_label": "Go to my applications",
        "cta_url": "/account/",
    },
}


def forwards(apps, schema_editor):
    CarouselSlide = apps.get_model("core", "CarouselSlide")
    for old_image, fields in UPDATES.items():
        CarouselSlide.objects.filter(static_image=old_image, image="").update(**fields)


def backwards(apps, schema_editor):
    CarouselSlide = apps.get_model("core", "CarouselSlide")
    CarouselSlide.objects.filter(static_image="img/slides/hero-passport.svg").update(static_image="img/slides/passport.svg")


class Migration(migrations.Migration):
    dependencies = [("core", "0002_seed_content")]
    operations = [migrations.RunPython(forwards, backwards)]
