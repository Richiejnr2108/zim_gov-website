"""
Site content that staff manage from /admin/ without touching code:
carousel slides (with pictures), service notices, information pages and FAQs.
"""
from django.db import models
from django.templatetags.static import static
from django.urls import reverse
from django.utils import timezone


class PublishedQuerySet(models.QuerySet):
    def live(self):
        return self.filter(is_published=True)


class CarouselSlide(models.Model):
    title = models.CharField(max_length=120)
    text = models.CharField(max_length=280, blank=True)
    image = models.ImageField(
        upload_to="public/carousel/", blank=True,
        help_text="Wide picture, ideally 1600×700 px. Leave empty to use the built-in illustration.",
    )
    static_image = models.CharField(
        max_length=200, blank=True,
        help_text="Built-in illustration path under /static/ (used when no picture is uploaded).",
    )
    image_alt = models.CharField("Image description", max_length=160, blank=True)
    cta_label = models.CharField("Button text", max_length=40, blank=True)
    cta_url = models.CharField("Button link", max_length=200, blank=True)
    order = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=True)

    objects = PublishedQuerySet.as_manager()

    class Meta:
        ordering = ["order", "id"]

    def __str__(self):
        return self.title

    @property
    def image_url(self):
        if self.image:
            return self.image.url
        if self.static_image:
            return static(self.static_image)
        return static("img/slides/passport.svg")


class Notice(models.Model):
    class Level(models.TextChoices):
        INFO = "info", "Information"
        WARNING = "warning", "Important"

    title = models.CharField(max_length=140)
    body = models.TextField()
    image = models.ImageField(upload_to="public/notices/", blank=True)
    level = models.CharField(max_length=10, choices=Level.choices, default=Level.INFO)
    published_at = models.DateTimeField(default=timezone.now)
    is_published = models.BooleanField(default=True)

    objects = PublishedQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at"]

    def __str__(self):
        return self.title


class Page(models.Model):
    """Simple information page, e.g. About, Privacy, Accessibility, Terms."""

    slug = models.SlugField(unique=True)
    title = models.CharField(max_length=140)
    summary = models.CharField(max_length=280, blank=True)
    body = models.TextField(help_text="Plain text. Blank lines start new paragraphs; lines starting with '## ' become headings.")
    hero_image = models.ImageField(upload_to="public/pages/", blank=True)
    show_in_footer = models.BooleanField(default=True)
    is_published = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PublishedQuerySet.as_manager()

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("core:page", args=[self.slug])

    def blocks(self):
        """Split body into ("h", text) / ("p", text) blocks for safe rendering."""
        out = []
        for chunk in self.body.replace("\r\n", "\n").split("\n\n"):
            chunk = chunk.strip()
            if not chunk:
                continue
            if chunk.startswith("## "):
                out.append(("h", chunk[3:].strip()))
            else:
                out.append(("p", chunk))
        return out


class FaqItem(models.Model):
    question = models.CharField(max_length=200)
    answer = models.TextField()
    order = models.PositiveSmallIntegerField(default=0)
    show_on_home = models.BooleanField(default=True)
    is_published = models.BooleanField(default=True)

    objects = PublishedQuerySet.as_manager()

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "FAQ item"

    def __str__(self):
        return self.question
