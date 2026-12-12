from django.db import migrations


def forwards(apps, schema_editor):
    """Drop the Victoria Falls illustration from the carousel (the slide's text stays)."""
    CarouselSlide = apps.get_model("core", "CarouselSlide")
    CarouselSlide.objects.filter(static_image="img/slides/falls.svg").update(static_image="", image_alt="")


class Migration(migrations.Migration):
    dependencies = [("core", "0003_gov_style_slides")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]
