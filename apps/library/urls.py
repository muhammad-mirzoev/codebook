from django.urls import path
from . import views

app_name = 'library'

urlpatterns = [
    path('shelf/', views.shelf_view, name='shelf'),
    path('add/', views.add_book_view, name='library_add'),
    path('remove/', views.remove_book_view, name='library_remove'),
    path('progress/', views.update_progress_view, name='library_progress'),
]