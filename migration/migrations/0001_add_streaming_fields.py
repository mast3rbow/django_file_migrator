# Generated migration for initial model and streaming support

from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('customers', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='DropboxFile',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('path', models.CharField(help_text='Path to file in Dropbox (e.g., /Documents/file.txt)', max_length=2048)),
                ('name', models.CharField(help_text='Original filename from Dropbox', max_length=256)),
                ('size', models.BigIntegerField(help_text='File size in bytes')),
                ('modified', models.DateTimeField(help_text='Last modification time from Dropbox')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('customer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='customers.customer')),
            ],
        ),
        migrations.CreateModel(
            name='MigrationTask',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('sharepoint_path', models.CharField(help_text='Destination path in SharePoint', max_length=2048)),
                ('status', models.CharField(choices=[('queued', 'Queued'), ('running', 'Running'), ('completed', 'Completed'), ('failed', 'Failed'), ('verified', 'Verified')], default='queued', help_text='Current migration status', max_length=20)),
                ('attempts', models.IntegerField(default=0, help_text='Number of migration attempts')),
                ('last_error', models.TextField(blank=True, help_text='Last error message if migration failed')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('progress_bytes', models.BigIntegerField(default=0, help_text='Number of bytes uploaded for this file')),
                ('total_bytes', models.BigIntegerField(default=0, help_text='Total file size in bytes for progress calculation')),
                ('verified_hash', models.CharField(blank=True, help_text='Content hash of verified file in SharePoint', max_length=256)),
                ('source_hash', models.CharField(blank=True, help_text='Content hash of source file in Dropbox (SHA256)', max_length=256)),
                ('started_at', models.DateTimeField(blank=True, help_text='When the migration task started', null=True)),
                ('uploaded_at', models.DateTimeField(blank=True, help_text='When the file completed uploading to SharePoint', null=True)),
                ('verified_at', models.DateTimeField(blank=True, help_text='When file verification completed', null=True)),
                ('customer', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='customers.customer')),
                ('file', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='migration.dropboxfile')),
            ],
        ),
        migrations.AddIndex(
            model_name='dropboxfile',
            index=models.Index(fields=['customer', 'path'], name='migration_d_custome_idx_path'),
        ),
        migrations.AddIndex(
            model_name='dropboxfile',
            index=models.Index(fields=['customer', 'created_at'], name='migration_d_custome_idx_created'),
        ),
        migrations.AddIndex(
            model_name='migrationtask',
            index=models.Index(fields=['customer', 'status', 'created_at'], name='migration_t_custome_idx_status'),
        ),
        migrations.AddIndex(
            model_name='migrationtask',
            index=models.Index(fields=['status', 'attempts'], name='migration_t_status_idx_attempts'),
        ),
        migrations.AddIndex(
            model_name='migrationtask',
            index=models.Index(fields=['customer', 'updated_at'], name='migration_t_custome_idx_updated'),
        ),
    ]

