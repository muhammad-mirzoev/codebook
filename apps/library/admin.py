from django.contrib import admin
from .models import UserBook


@admin.register(UserBook)
class UserBookAdmin(admin.ModelAdmin):
    list_display = ['user', 'book', 'status', 'current_page', 'added_at', 'updated_at']
    list_filter = ['status']
    search_fields = ['user__username', 'user__email', 'book__title']
    readonly_fields = ['added_at', 'updated_at', 'started_at', 'finished_at']
    ordering = ['-updated_at']