from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import CustomUser
from .forms import (
    RegisterForm, LoginForm, ProfileEditForm,
    AvatarForm, CoverForm, PrivacyForm
)
from apps.library.models import UserBook


# --- Регистрация ---
def register_view(request):
    if request.user.is_authenticated:
        return redirect('books:home')

    form = RegisterForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, f'Добро пожаловать, {user.username}! 🎉')
            return redirect('books:home')
        else:
            messages.error(request, 'Проверьте правильность введённых данных.')

    return render(request, 'users/register.html', {'form': form})


# --- Логин ---
def login_view(request):
    if request.user.is_authenticated:
        return redirect('books:home')

    form = LoginForm(request, data=request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            email = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(request, username=email, password=password)
            if user is not None:
                login(request, user)
                user.last_seen = timezone.now()
                user.save(update_fields=['last_seen'])
                messages.success(request, f'Привет, {user.username}! 👋')
                next_url = request.GET.get('next')
                return redirect(next_url or 'books:home')
        else:
            messages.error(request, 'Неверный email или пароль.')

    return render(request, 'users/login.html', {'form': form})


# --- Логаут ---
@login_required
def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из аккаунта.')
    return redirect('users:login')


# --- Профиль (чужой или свой) ---
def profile_view(request, username):
    profile_user = get_object_or_404(CustomUser, username=username)

    # если профиль закрытый и смотрит не владелец
    if not profile_user.is_profile_public and request.user != profile_user:
        return render(request, 'users/private_profile.html', {
            'profile_user': profile_user
        })

    tab = request.GET.get('tab', 'reading')

    user_books = UserBook.objects.filter(
        user=profile_user
    ).select_related(
        'book',
        'book__category'
    )

    if tab == 'reading':
        user_books = user_books.filter(status='reading')

    elif tab == 'saved':
        user_books = user_books.filter(status='saved')

    elif tab == 'finished':
        user_books = user_books.filter(status='finished')

    context = {
        'profile_user': profile_user,
        'user_books': user_books,
        'tab': tab,
        'is_owner': request.user == profile_user,
    }

    return render(request, 'users/profile.html', context)


# --- Редактирование профиля ---
@login_required
def profile_edit_view(request):
    form = ProfileEditForm(request.POST or None, instance=request.user)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлён! ✅')
            return redirect('users:profile', username=request.user.username)
        else:
            messages.error(request, 'Ошибка при сохранении.')

    return render(request, 'users/profile_edit.html', {'form': form})


# --- Смена аватара ---
@login_required
def avatar_upload_view(request):
    if request.method == 'POST':
        form = AvatarForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Аватар обновлён! ✅')
        else:
            messages.error(request, 'Ошибка загрузки аватара.')
    return redirect('users:profile_edit')


# --- Смена баннера ---
@login_required
def cover_upload_view(request):
    if request.method == 'POST':
        form = CoverForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Баннер обновлён! ✅')
        else:
            messages.error(request, 'Ошибка загрузки баннера.')
    return redirect('users:profile_edit')


# --- Настройки приватности ---
@login_required
def privacy_settings_view(request):
    form = PrivacyForm(request.POST or None, instance=request.user)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            messages.success(request, 'Настройки сохранены! ✅')
            return redirect('users:privacy_settings')
    return redirect('users:profile_edit')


# --- Удаление аккаунта ---
@login_required
@require_POST
def delete_account_view(request):
    user = request.user
    logout(request)  # сначала разлогиниваем
    user.delete()    # удаляем пользователя
    messages.success(request, 'Ваш аккаунт успешно удалён.')
    return redirect('books:home')
