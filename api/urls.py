from django.urls import include, path
from rest_framework.routers import DefaultRouter

from api.views import CatRelationViewSet, CatViewSet, MeViewSet


router = DefaultRouter()
router.register("users/me", MeViewSet, basename="users-me")
router.register("cats", CatViewSet, basename="cats")
router.register("cat-relations", CatRelationViewSet, basename="cat-relations")

urlpatterns = [
    path("", include(router.urls)),
]
