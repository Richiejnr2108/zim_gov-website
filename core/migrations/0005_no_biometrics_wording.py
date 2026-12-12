from django.db import migrations

# Renewals no longer need a biometrics visit. Update the built-in wording,
# but only where staff haven't already edited it.
SLIDE_TEXT = {
    "Apply from home, upload your documents and pay securely. Visit the office once for biometrics.":
        "Apply from home, upload your documents and a recent passport photo, and pay securely. Visit the office only to collect.",
    "See when your application is reviewed, when biometrics is booked and when your passport is ready.":
        "See when your application is reviewed, when your photo is verified and when your passport is ready.",
    "Follow every step — review, biometrics, printing and collection — from your account or with your reference number.":
        "Follow every step — review, photo verification, printing and collection — from your account or with your reference number.",
}
NOTICE_BODY = {
    "Please bring your original expired passport and national ID to your biometrics appointment. Copies are not accepted.":
        "Please bring your original expired passport and national ID when you collect your new passport. Copies are not accepted.",
}
PAGE_BODY_REPLACE = (
    "You visit your chosen passport office once for biometrics (fingerprints and a live photo) and again to collect your new passport.",
    "Only collecting your new passport. There's no biometrics visit: your fingerprints and photo were captured for your first "
    "passport, so officers check the new photo you upload against your existing record.",
)
FAQ_ANSWER = {
    "Ordinary about 6 weeks, Express about 2 weeks and Emergency about 3 working days after biometrics.":
        "Ordinary about 6 weeks, Express about 2 weeks and Emergency about 3 working days once your photo and documents are verified.",
    "Online payment is being connected with our banking partner. Until then you can use the test payment flow, or pay at the office during biometrics.":
        "Online payment is being connected with our banking partner. Until then you can use the test payment flow, or pay at the office when you collect your passport.",
    "A recent colour photo with a plain light background, facing the camera, with no hat, sunglasses or filters. JPG or PNG under 5 MB.":
        "A recent colour passport photo from any photo studio or your phone: plain light background, facing the camera, "
        "no hat, sunglasses or filters. JPG or PNG under 5 MB. It's checked against your existing passport record, so no biometrics visit is needed.",
}
NEW_FAQ = ("Do I need to go for biometrics?",
           "No. Your fingerprints and photo were captured when you got your first passport. For a renewal you just upload a "
           "recent passport photo, and officers check it against your existing record. The only visit is to collect your new passport.")


def forwards(apps, schema_editor):
    CarouselSlide = apps.get_model("core", "CarouselSlide")
    Notice = apps.get_model("core", "Notice")
    Page = apps.get_model("core", "Page")
    FaqItem = apps.get_model("core", "FaqItem")
    for old, new in SLIDE_TEXT.items():
        CarouselSlide.objects.filter(text=old).update(text=new)
    for old, new in NOTICE_BODY.items():
        Notice.objects.filter(body=old).update(body=new)
    old, new = PAGE_BODY_REPLACE
    for page in Page.objects.filter(body__contains=old):
        page.body = page.body.replace(old, new)
        page.save(update_fields=["body"])
    for old, new in FAQ_ANSWER.items():
        FaqItem.objects.filter(answer=old).update(answer=new)
    if not FaqItem.objects.filter(question=NEW_FAQ[0]).exists():
        FaqItem.objects.create(question=NEW_FAQ[0], answer=NEW_FAQ[1], order=1)


class Migration(migrations.Migration):
    dependencies = [("core", "0004_remove_falls_picture")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
