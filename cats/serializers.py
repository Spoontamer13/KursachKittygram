from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from cats.models import Cat, CatRelation


class CatSerializer(serializers.ModelSerializer):
    owner = serializers.StringRelatedField(read_only=True)
    owner_id = serializers.IntegerField(source="owner.id", read_only=True)

    class Meta:
        model = Cat
        fields = (
            "id",
            "name",
            "slug",
            "owner",
            "owner_id",
            "breed",
            "color",
            "gender",
            "birth_date",
            "bio",
            "photo",
            "is_public",
            "created_at",
            "updated_at",
        )
        read_only_fields = ("owner", "owner_id", "created_at", "updated_at")


class CatRelationSerializer(serializers.ModelSerializer):
    parent_name = serializers.CharField(source="parent.name", read_only=True)
    parent_slug = serializers.CharField(source="parent.slug", read_only=True)
    child_name = serializers.CharField(source="child.name", read_only=True)
    child_slug = serializers.CharField(source="child.slug", read_only=True)
    created_by = serializers.StringRelatedField(read_only=True)

    class Meta:
        model = CatRelation
        fields = (
            "id",
            "parent",
            "parent_name",
            "parent_slug",
            "child",
            "child_name",
            "child_slug",
            "relation_type",
            "created_by",
            "created_at",
        )
        read_only_fields = ("created_by", "created_at")

    def validate(self, attrs):
        instance = CatRelation(**attrs)
        if self.instance:
            instance.pk = self.instance.pk
            instance.created_by = self.instance.created_by
        else:
            instance.created_by = self.context["request"].user
        try:
            instance.clean()
        except DjangoValidationError as exc:
            raise serializers.ValidationError(exc.messages) from exc
        return attrs


class FamilyTreeSerializer(serializers.Serializer):
    cat = CatSerializer()
    parents = CatRelationSerializer(many=True)
    children = CatRelationSerializer(many=True)
    siblings = CatSerializer(many=True)
    ancestors = CatSerializer(many=True)
    descendants = CatSerializer(many=True)
