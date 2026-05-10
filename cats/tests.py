from django.contrib.auth import get_user_model
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from cats.models import Cat, CatRelation


@override_settings(MEDIA_ROOT="/tmp/kittygram-test-media")
class KittygramFamilyTreeTests(APITestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_user(username="owner", password="pass12345")
        self.other = User.objects.create_user(username="other", password="pass12345")
        self.admin = User.objects.create_user(username="admin", password="pass12345", is_staff=True, role=User.Role.ADMIN)
        self.mother = Cat.objects.create(name="Марта", slug="marta", owner=self.owner, gender=Cat.Gender.FEMALE)
        self.father = Cat.objects.create(name="Барс", slug="bars", owner=self.owner, gender=Cat.Gender.MALE)
        self.child = Cat.objects.create(name="Луна", slug="luna", owner=self.owner, gender=Cat.Gender.FEMALE)
        self.grandchild = Cat.objects.create(name="Симба", slug="simba", owner=self.owner, gender=Cat.Gender.MALE)

    def test_owner_can_create_cat(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            "/api/cats/",
            {"name": "Персик", "slug": "persik", "breed": "Сибирская", "gender": "male", "is_public": True},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(Cat.objects.get(slug="persik").owner, self.owner)

    def test_guest_cannot_create_cat(self):
        response = self.client.post("/api/cats/", {"name": "Персик", "slug": "persik"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_owner_can_create_parent_relation(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            "/api/cat-relations/",
            {"parent": self.mother.id, "child": self.child.id, "relation_type": "mother"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(CatRelation.objects.filter(parent=self.mother, child=self.child).exists())

    def test_cannot_make_cat_parent_of_itself(self):
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            "/api/cat-relations/",
            {"parent": self.child.id, "child": self.child.id, "relation_type": "parent"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_cannot_create_cycle_in_family_tree(self):
        CatRelation.objects.create(parent=self.mother, child=self.child, relation_type="mother", created_by=self.owner)
        CatRelation.objects.create(parent=self.child, child=self.grandchild, relation_type="mother", created_by=self.owner)
        self.client.force_authenticate(self.owner)
        response = self.client.post(
            "/api/cat-relations/",
            {"parent": self.grandchild.id, "child": self.mother.id, "relation_type": "parent"},
            format="json",
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_family_tree_returns_parents_and_descendants(self):
        CatRelation.objects.create(parent=self.mother, child=self.child, relation_type="mother", created_by=self.owner)
        CatRelation.objects.create(parent=self.father, child=self.child, relation_type="father", created_by=self.owner)
        CatRelation.objects.create(parent=self.child, child=self.grandchild, relation_type="mother", created_by=self.owner)
        response = self.client.get(f"/api/cats/{self.child.slug}/family-tree/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["parents"]), 2)
        self.assertEqual(response.data["descendants"][0]["slug"], "simba")

    def test_non_owner_cannot_edit_cat(self):
        self.client.force_authenticate(self.other)
        response = self.client.patch(f"/api/cats/{self.child.slug}/", {"name": "Чужая правка"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_admin_can_edit_any_cat(self):
        self.client.force_authenticate(self.admin)
        response = self.client.patch(f"/api/cats/{self.child.slug}/", {"name": "Луна II"}, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.child.refresh_from_db()
        self.assertEqual(self.child.name, "Луна II")
