from django.contrib import admin

from cats.models import Cat, CatRelation


@admin.register(Cat)
class CatAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "owner", "breed", "gender", "is_public", "created_at")
    list_filter = ("gender", "is_public", "breed")
    search_fields = ("name", "slug", "breed", "color", "owner__username")
    prepopulated_fields = {"slug": ("name",)}
    autocomplete_fields = ("owner",)


@admin.register(CatRelation)
class CatRelationAdmin(admin.ModelAdmin):
    list_display = ("parent", "child", "relation_type", "created_by", "created_at")
    list_filter = ("relation_type",)
    search_fields = ("parent__name", "child__name", "created_by__username")
    autocomplete_fields = ("parent", "child", "created_by")
