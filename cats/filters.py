import django_filters

from cats.models import Cat, CatRelation


class CatFilter(django_filters.FilterSet):
    owner = django_filters.CharFilter(field_name="owner__username")

    class Meta:
        model = Cat
        fields = ("owner", "breed", "gender", "is_public")


class CatRelationFilter(django_filters.FilterSet):
    parent = django_filters.CharFilter(field_name="parent__slug")
    child = django_filters.CharFilter(field_name="child__slug")

    class Meta:
        model = CatRelation
        fields = ("parent", "child", "relation_type")
