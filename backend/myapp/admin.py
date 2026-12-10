from django import forms
from django.contrib import admin
from django.db import transaction, connections

from .models import Album, Song, SongChord, Instrument, Musician, MusicianInstrument, Singer, Plan, PlanSong, PlanLeadSinger


class SongAdminForm(forms.ModelForm):
    powerpoint_file = forms.FileField(required=False, help_text="Upload a PowerPoint file.")

    class Meta:
        model = Song
        fields = '__all__'

    def save(self, commit=True):
        instance = super().save(commit=False)
        powerpoint_file = self.cleaned_data.get('powerpoint_file')
        if powerpoint_file:
            instance.powerpoint = powerpoint_file.read()
        if commit:
            instance.save()
        return instance


class SongChordInlineForm(forms.ModelForm):
    chord_upload = forms.FileField(
        required=False,
        help_text="Upload the PDF for this key. Leave blank to keep the current file.",
    )

    class Meta:
        model = SongChord
        exclude = ('song', 'chord_pdf')

    def clean(self):
        cleaned_data = super().clean()
        upload = cleaned_data.get('chord_upload')
        if self.has_changed() and not self.instance.pk and not upload:
            self.add_error('chord_upload', 'Upload a PDF for this key.')
        if upload:
            signature = upload.read(5)
            upload.seek(0)
            if not upload.name.lower().endswith('.pdf') or signature != b'%PDF-':
                self.add_error('chord_upload', 'Upload a valid PDF file.')
        return cleaned_data

    def save(self, commit=True):
        instance = super().save(commit=False)
        upload = self.cleaned_data.get('chord_upload')
        if upload:
            instance.chord_pdf = upload.read()
            instance.filename = upload.name
        if commit:
            instance.save()
        return instance


class SongChordInline(admin.TabularInline):
    model = SongChord
    form = SongChordInlineForm
    extra = 1
    fields = ('key', 'chord_upload', 'filename')
    readonly_fields = ('filename',)


class SongAdmin(admin.ModelAdmin):
    form = SongAdminForm
    inlines = [SongChordInline]
    list_display = ['title', 'original_key', 'album', 'created_at', 'updated_at']
    search_fields = ['title', 'original_key', 'album__title']
    fieldsets = (
        (None, {
            'fields': ('title', 'original_link', 'original_key', 'album', 'verse', 'structure', 'powerpoint_file')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
        }),
    )
    readonly_fields = ('created_at', 'updated_at')

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('album')


class PlanSongForm(forms.ModelForm):
    class Meta:
        model = PlanSong
        fields = '__all__'

    def validate_unique(self):
        """
        Skip Django's model-level unique validation so we don't block swaps like 1↔2.
        DB (deferrable) constraint will still enforce uniqueness at commit.
        """
        return


class PlanSongInline(admin.TabularInline):
    model = PlanSong
    form = PlanSongForm
    extra = 0
    fields = ('song', 'order')
    raw_id_fields = ('song',)
    ordering = ('order',)


class PlanLeadSingerForm(forms.ModelForm):
    class Meta:
        model = PlanLeadSinger
        fields = '__all__'

    def validate_unique(self):
        return


class PlanLeadSingerInline(admin.TabularInline):
    model = PlanLeadSinger
    form = PlanLeadSingerForm
    extra = 0
    fields = ('singer', 'order')
    raw_id_fields = ('singer',)
    ordering = ('order',)


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    inlines = [PlanLeadSingerInline, PlanSongInline]
    list_display = ('date', 'day_type')

    def formfield_for_manytomany(self, db_field, request, **kwargs):
        from .models import Singer
        if db_field.name in ('singers', 'lead_singers', 'choir'):
            kwargs['queryset'] = Singer.objects.order_by('first_name', 'last_name')
        return super().formfield_for_manytomany(db_field, request, **kwargs)

    def save_related(self, request, form, formsets, change):
        with transaction.atomic():
            with connections['default'].cursor() as cursor:
                cursor.execute('SET CONSTRAINTS ALL DEFERRED')
            super().save_related(request, form, formsets, change)


admin.site.register(Song, SongAdmin)
admin.site.register(Album)
admin.site.register(Instrument)
admin.site.register(Musician)
@admin.register(MusicianInstrument)
class MusicianInstrumentAdmin(admin.ModelAdmin):
    def get_queryset(self, request):
        return super().get_queryset(request).select_related('musician', 'instrument')


admin.site.register(Singer)
