from django.urls import path
from . import views

urlpatterns = [
    path("yazarlar/", views.yazar_listesi, name="yazar_listesi"),
    path("yazar/<int:id>/", views.yazar_detay, name="yazar_detay"),
]
