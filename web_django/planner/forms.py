from django import forms

from .models import Movie, MovieStatus


class MovieForm(forms.ModelForm):
    status = forms.ModelChoiceField(
        queryset=MovieStatus.objects.all(),
        to_field_name="code",
        initial="soon",
        empty_label=None,
        widget=forms.Select(attrs={
            'class': 'form-select',
            'title': 'Скоро в прокате, в прокате или архив',
        }),
    )

    class Meta:
        model = Movie
        fields = ['title', 'description', 'status', 'duration', 'genre', 'premiere_date']

        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Например: Северное сияние',
                'title': 'Полное название фильма, до 200 символов',
                'autocomplete': 'off',
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Краткое описание сюжета',
                'title': 'Описание фильма для карточки в афише',
            }),
            'status': forms.Select(attrs={
                'class': 'form-select',
                'title': 'Скоро в прокате, в прокате или архив',
            }),
            'duration': forms.NumberInput(attrs={
                'class': 'form-control',
                'min': 1,
                'max': 600,
                'step': 1,
                'placeholder': '90',
                'title': 'Продолжительность в минутах, от 1 до 600',
            }),
            'genre': forms.Select(attrs={
                'class': 'form-select',
                'title': 'Основной жанр фильма',
            }),
            'premiere_date': forms.DateTimeInput(attrs={
                'class': 'form-control',
                'type': 'datetime-local',
                'title': 'Дата и время премьеры',
            }),
        }
        error_messages = {
            'title': {'required': 'This field is required.'},
            'status': {'required': 'This field is required.'},
            'duration': {'required': 'This field is required.'},
        }
