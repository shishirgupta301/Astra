# Step 2: Admin config — register UserProfile in Django admin
from django.contrib import admin
from .models import UserProfile


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'telegram_chat_id', 'phone_number', 'created_at')
    search_fields = ('user__email', 'user__username', 'telegram_chat_id')
    list_filter = ('created_at',)
