from django.db import migrations

OFFICES = [
    ("Harare Passport Office", "Harare", "Makombe Complex, Herbert Chitepo Ave"),
    ("Bulawayo Passport Office", "Bulawayo", "Mhlahlandlela Government Complex"),
    ("Mutare Passport Office", "Mutare", "Mutare Government Complex"),
    ("Gweru Passport Office", "Gweru", "Gweru Government Complex"),
    ("Masvingo Passport Office", "Masvingo", "Masvingo Government Complex"),
]


def seed(apps, schema_editor):
    Office = apps.get_model("passports", "PassportOffice")
    for name, city, address in OFFICES:
        Office.objects.get_or_create(name=name, defaults={"city": city, "address": address})


def unseed(apps, schema_editor):
    Office = apps.get_model("passports", "PassportOffice")
    Office.objects.filter(name__in=[o[0] for o in OFFICES]).delete()


class Migration(migrations.Migration):
    dependencies = [("passports", "0001_initial")]
    operations = [migrations.RunPython(seed, unseed)]
