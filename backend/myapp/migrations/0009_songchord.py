from django.db import migrations, models
import django.db.models.deletion


KEY_CHOICES = (
    ("DEFAULT", "DEFAULT"),
    ("C", "C"), ("C#", "C#"), ("Db", "Db"), ("D", "D"),
    ("D#", "D#"), ("Eb", "Eb"), ("E", "E"), ("F", "F"),
    ("F#", "F#"), ("Gb", "Gb"), ("G", "G"), ("G#", "G#"),
    ("Ab", "Ab"), ("A", "A"), ("A#", "A#"), ("Bb", "Bb"),
    ("B", "B"),
)


def move_legacy_chords(apps, schema_editor):
    database = schema_editor.connection.alias
    Song = apps.get_model("myapp", "Song")
    SongChord = apps.get_model("myapp", "SongChord")

    for song in Song.objects.using(database).exclude(chords__isnull=True).iterator():
        SongChord.objects.using(database).create(
            song_id=song.pk,
            key="DEFAULT",
            filename=f"{song.title}_DEFAULT_chords.pdf",
            chord_pdf=song.chords,
        )


def restore_legacy_chords(apps, schema_editor):
    database = schema_editor.connection.alias
    Song = apps.get_model("myapp", "Song")
    SongChord = apps.get_model("myapp", "SongChord")

    for chord in SongChord.objects.using(database).filter(key="DEFAULT").iterator():
        Song.objects.using(database).filter(pk=chord.song_id).update(chords=chord.chord_pdf)


class Migration(migrations.Migration):
    dependencies = [
        ("myapp", "0008_song_structure_plan_choir"),
    ]

    operations = [
        migrations.CreateModel(
            name="SongChord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("key", models.CharField(choices=KEY_CHOICES, default="DEFAULT", max_length=8)),
                ("filename", models.CharField(blank=True, max_length=255)),
                ("chord_pdf", models.BinaryField(blank=True, null=True)),
                ("song", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="chord_files", to="myapp.song")),
            ],
            options={
                "ordering": ["key"],
            },
        ),
        migrations.AddConstraint(
            model_name="songchord",
            constraint=models.UniqueConstraint(fields=("song", "key"), name="uniq_song_chord_key"),
        ),
        migrations.RunPython(move_legacy_chords, restore_legacy_chords),
        migrations.RemoveField(
            model_name="song",
            name="chords",
        ),
    ]
