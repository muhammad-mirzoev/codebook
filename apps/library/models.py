from django.db import models
from django.utils import timezone
from apps.users.models import CustomUser
from apps.books.models import Book


class UserBook(models.Model):

    STATUS_CHOICES = [
        ('reading', 'Читаю'),
        ('saved', 'Сохранено'),
        ('finished', 'Прочитано'),
    ]

    user = models.ForeignKey(CustomUser, on_delete=models.CASCADE, related_name='user_books')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='user_books')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='saved')

    # Прогресс чтения
    current_page = models.PositiveIntegerField(default=0)

    # Даты
    added_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    started_at = models.DateTimeField(blank=True, null=True)   # когда начал читать
    finished_at = models.DateTimeField(blank=True, null=True)   # когда дочитал

    class Meta:
        verbose_name = 'Книга пользователя'
        verbose_name_plural = 'Книги пользователей'
        unique_together = ('user', 'book')   # одна книга - один статус
        ordering = ['-updated_at']

    def __str__(self):
        return f'{self.user.username} - {self.book.title} [{self.status}]'

    def get_progress_percent(self):
        if self.book.pages and self.current_page:
            return min(int((self.current_page / self.book.pages) * 100), 100)
        return 0

    def save(self, *args, **kwargs):
        # Автоматически проставляем даты
        if self.status == 'reading' and not self.started_at:
            self.started_at = timezone.now()
        if self.status == 'finished' and not self.finished_at:
            self.finished_at = timezone.now()

        super().save(*args, **kwargs)
        self._update_user_stats()

    def delete(self, *args, **kwargs):
        super().delete(*args, **kwargs)
        self._update_user_stats()

    def _update_user_stats(self):
        user = self.user
        user.books_reading_count = UserBook.objects.filter(user=user, status='reading').count()
        user.books_saved_count = UserBook.objects.filter(user=user, status='saved').count()
        user.books_read_count = UserBook.objects.filter(user=user, status='finished').count()
        user.save(update_fields=['books_reading_count', 'books_saved_count', 'books_read_count'])


class BookView(models.Model):
    book = models.ForeignKey(
        Book,
        on_delete=models.CASCADE,
        related_name='views'
    )

    user = models.ForeignKey(
        CustomUser,
        on_delete=models.CASCADE,
        null=True,
        blank=True
    )

    session_key = models.CharField(
        max_length=40,
        null=True,
        blank=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        verbose_name = 'Просмотр книги'
        verbose_name_plural = 'Просмотры книг'

        constraints = [
            models.UniqueConstraint(
                fields=['book', 'user'],
                name='unique_book_user_view'
            ),
            models.UniqueConstraint(
                fields=['book', 'session_key'],
                name='unique_book_session_view'
            ),
        ]

    def __str__(self):
        if self.user:
            return f'{self.user.username} → {self.book.title}'
        return f'{self.session_key} → {self.book.title}'