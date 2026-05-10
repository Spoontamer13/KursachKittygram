from django.views.generic import TemplateView
from drf_spectacular.utils import extend_schema
from rest_framework import permissions, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from api.permissions import IsCatOwnerOrAdminOrReadOnly, IsRelationOwnerOrAdminOrReadOnly, is_admin
from cats.filters import CatFilter, CatRelationFilter
from cats.models import Cat, CatRelation
from cats.serializers import CatRelationSerializer, CatSerializer
from users.serializers import UserSerializer


class FrontendView(TemplateView):
    template_name = "api/index.html"


class MeViewSet(viewsets.ViewSet):
    permission_classes = (permissions.IsAuthenticated,)

    @extend_schema(summary="Профиль текущего пользователя", responses=UserSerializer)
    def list(self, request):
        return Response(UserSerializer(request.user).data)


class CatViewSet(viewsets.ModelViewSet):
    serializer_class = CatSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly, IsCatOwnerOrAdminOrReadOnly)
    lookup_field = "slug"
    filterset_class = CatFilter
    search_fields = ("name", "breed", "color", "bio", "owner__username")
    ordering_fields = ("name", "birth_date", "created_at")
    ordering = ("name",)

    def get_queryset(self):
        queryset = Cat.objects.select_related("owner").prefetch_related("parent_links", "children_links")
        user = self.request.user
        if is_admin(user):
            return queryset
        if user.is_authenticated:
            return queryset.filter(is_public=True) | queryset.filter(owner=user)
        return queryset.filter(is_public=True)

    def perform_create(self, serializer):
        serializer.save(owner=self.request.user)

    def _collect_ancestors(self, cat):
        result = []
        seen = set()
        stack = list(CatRelation.objects.filter(child=cat).values_list("parent_id", flat=True))
        while stack:
            cat_id = stack.pop()
            if cat_id in seen:
                continue
            seen.add(cat_id)
            result.append(cat_id)
            stack.extend(CatRelation.objects.filter(child_id=cat_id).values_list("parent_id", flat=True))
        return Cat.objects.filter(id__in=result).select_related("owner")

    def _collect_descendants(self, cat):
        result = []
        seen = set()
        stack = list(CatRelation.objects.filter(parent=cat).values_list("child_id", flat=True))
        while stack:
            cat_id = stack.pop()
            if cat_id in seen:
                continue
            seen.add(cat_id)
            result.append(cat_id)
            stack.extend(CatRelation.objects.filter(parent_id=cat_id).values_list("child_id", flat=True))
        return Cat.objects.filter(id__in=result).select_related("owner")

    def _siblings(self, cat):
        parent_ids = CatRelation.objects.filter(child=cat).values_list("parent_id", flat=True)
        sibling_ids = CatRelation.objects.filter(parent_id__in=parent_ids).exclude(child=cat).values_list("child_id", flat=True)
        return Cat.objects.filter(id__in=sibling_ids).select_related("owner").distinct()

    @extend_schema(summary="Семейное древо кота")
    @action(detail=True, methods=["get"], url_path="family-tree")
    def family_tree(self, request, slug=None):
        cat = self.get_object()
        data = {
            "cat": CatSerializer(cat, context=self.get_serializer_context()).data,
            "parents": CatRelationSerializer(cat.parent_links.select_related("parent", "child", "created_by"), many=True).data,
            "children": CatRelationSerializer(cat.children_links.select_related("parent", "child", "created_by"), many=True).data,
            "siblings": CatSerializer(self._siblings(cat), many=True).data,
            "ancestors": CatSerializer(self._collect_ancestors(cat), many=True).data,
            "descendants": CatSerializer(self._collect_descendants(cat), many=True).data,
        }
        return Response(data)

    @extend_schema(summary="Предки кота")
    @action(detail=True, methods=["get"])
    def ancestors(self, request, slug=None):
        return Response(CatSerializer(self._collect_ancestors(self.get_object()), many=True).data)

    @extend_schema(summary="Потомки кота")
    @action(detail=True, methods=["get"])
    def descendants(self, request, slug=None):
        return Response(CatSerializer(self._collect_descendants(self.get_object()), many=True).data)

    @extend_schema(summary="Братья и сестры кота")
    @action(detail=True, methods=["get"])
    def siblings(self, request, slug=None):
        return Response(CatSerializer(self._siblings(self.get_object()), many=True).data)


class CatRelationViewSet(viewsets.ModelViewSet):
    serializer_class = CatRelationSerializer
    permission_classes = (permissions.IsAuthenticatedOrReadOnly, IsRelationOwnerOrAdminOrReadOnly)
    filterset_class = CatRelationFilter
    search_fields = ("parent__name", "child__name")
    ordering_fields = ("created_at", "parent__name", "child__name")

    def get_queryset(self):
        queryset = CatRelation.objects.select_related("parent", "child", "created_by", "parent__owner", "child__owner")
        user = self.request.user
        if is_admin(user):
            return queryset
        if user.is_authenticated:
            return (
                queryset.filter(parent__is_public=True, child__is_public=True)
                | queryset.filter(parent__owner=user)
                | queryset.filter(child__owner=user)
            )
        return queryset.filter(parent__is_public=True, child__is_public=True)

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)
