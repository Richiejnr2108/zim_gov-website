from django.contrib import admin
from django.utils.html import format_html

from .models import CarouselSlide, FaqItem, Notice, Page


@admin.register(CarouselSlide)
class CarouselSlideAdmin(admin.ModelAdmin):
    list_display = ("preview", "title", "order", "is_published")
    list_display_links = ("preview", "title")
    list_editable = ("order", "is_published")

    @admin.display(description="Picture")
    def preview(self, obj):
        return format_html('<img src="{}" alt="" style="height:48px;border-radius:4px">', obj.image_url)


@admin.register(Notice)
class NoticeAdmin(admin.ModelAdmin):
    list_display = ("title", "level", "published_at", "is_published")
    list_filter = ("level", "is_published")
    list_editable = ("is_published",)
    search_fields = ("title", "body")


@admin.register(Page)
class PageAdmin(admin.ModelAdmin):
    list_display = ("title", "slug", "show_in_footer", "is_published", "updated_at")
    list_editable = ("show_in_footer", "is_published")
    prepopulated_fields = {"slug": ("title",)}


@admin.register(FaqItem)
class FaqItemAdmin(admin.ModelAdmin):
    list_display = ("question", "order", "show_on_home", "is_published")
    list_editable = ("order", "show_on_home", "is_published")
