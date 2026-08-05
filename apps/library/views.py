import json
from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.db.models import Count
from .models import UserBook
from apps.books.models import Book


@login_required
def shelf_view(request):
    tab = request.GET.get('tab', 'reading')

    STATUS_MAP = {
        'reading': 'reading',
        'saved': 'saved',
        'finished': 'finished',
    }

    status = STATUS_MAP.get(tab, 'reading')

    user_books = (
        UserBook.objects
        .filter(user=request.user, status=status)
        .select_related('book', 'book__category', 'book__author')
        .order_by('-updated_at')
    )

    counts = (
        UserBook.objects
        .filter(user=request.user)
        .values('status')
        .annotate(total=Count('id'))
    )
    counts_map = {item['status']: item['total'] for item in counts}

    context = {
        'user_books': user_books,
        'tab': tab,
        'count_reading': counts_map.get('reading', 0),
        'count_saved': counts_map.get('saved', 0),
        'count_finished': counts_map.get('finished', 0),
    }
    return render(request, 'library/shelf.html', context)


@login_required
@require_POST
def add_book_view(request):
    try:
        data = json.loads(request.body)
        book_slug = data.get('book_slug')
        status = data.get('status', 'saved')

        if status not in ['reading', 'saved', 'finished']:
            return JsonResponse({'success': False, 'error': 'Неверный статус'}, status=400)

        book = get_object_or_404(Book, slug=book_slug, is_published=True)

        user_book, created = UserBook.objects.get_or_create(
            user=request.user,
            book=book,
            defaults={'status': status}
        )

        if not created:
            user_book.status = status
            user_book.save()

        # Обновляем счётчик, сохранений у книги
        book.saves_count = UserBook.objects.filter(book=book).count()
        book.save(update_fields=['saves_count'])

        return JsonResponse({
            'success': True,
            'created': created,
            'status': user_book.status,
        })

    except (json.JSONDecodeError, Exception) as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@require_POST
def remove_book_view(request):
    try:
        data = json.loads(request.body)
        book_slug = data.get('book_slug')

        book = get_object_or_404(Book, slug=book_slug)
        deleted, _ = UserBook.objects.filter(user=request.user, book=book).delete()

        # Обновляем счётчик
        book.saves_count = UserBook.objects.filter(book=book).count()
        book.save(update_fields=['saves_count'])
        return JsonResponse({'success': True, 'deleted': deleted > 0})

    except (json.JSONDecodeError, Exception) as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)


@login_required
@require_POST
def update_progress_view(request):
    try:
        data = json.loads(request.body)
        book_slug = data.get('book_slug')
        current_page = int(data.get('current_page', 0))

        book = get_object_or_404(Book, slug=book_slug)
        user_book = get_object_or_404(UserBook, user=request.user, book=book)

        user_book.current_page = current_page
        if book.pages and current_page >= book.pages:
            user_book.status = 'finished'
        user_book.save()

        return JsonResponse({
            'success': True,
            'progress': user_book.get_progress_percent(),
            'status': user_book.status,
        })

    except (json.JSONDecodeError, ValueError, Exception) as e:
        return JsonResponse({'success': False, 'error': str(e)}, status=400)