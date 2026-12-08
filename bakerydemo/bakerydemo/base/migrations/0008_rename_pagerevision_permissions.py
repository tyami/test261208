from django.conf import settings
from django.db import migrations

# Wagtail 4.0이 PageRevision을 Revision으로 바꿨다. 2022년 DB(Wagtail 2.16)에서 한 번에 올리면
# 옛 권한(add_pagerevision …)이 남은 채로 새 권한(add_revision …)이 또 만들어져,
# Django가 마이그레이션 끝에 "permission rename conflict"로 멈춘다.
# 후처리가 돌기 전에 옛 권한을 새 권한으로 합쳐 두면 충돌이 없다(새 권한이 없으면 이름만 바꾼다).
# 새로 만든 DB에는 옛 권한이 없으므로 아무것도 하지 않는다.
RENAMES = {
    'add_pagerevision': ('add_revision', 'Can add revision'),
    'change_pagerevision': ('change_revision', 'Can change revision'),
    'delete_pagerevision': ('delete_revision', 'Can delete revision'),
    'view_pagerevision': ('view_revision', 'Can view revision'),
}


def rename_permissions(apps, schema_editor):
    Permission = apps.get_model('auth', 'Permission')
    ContentType = apps.get_model('contenttypes', 'ContentType')
    Group = apps.get_model('auth', 'Group')
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    try:
        content_type = ContentType.objects.get(app_label='wagtailcore', model='revision')
    except ContentType.DoesNotExist:
        return
    for old_codename, (new_codename, name) in RENAMES.items():
        old = Permission.objects.filter(content_type=content_type, codename=old_codename).first()
        if old is None:
            continue
        new = Permission.objects.filter(content_type=content_type, codename=new_codename).first()
        if new is None:
            Permission.objects.filter(pk=old.pk).update(codename=new_codename, name=name)
            continue
        # 새 권한이 이미 있으면 옛 권한의 부여 내역을 새 권한으로 옮기고 옛 권한을 지운다.
        for through, owner in ((Group.permissions.through, 'group_id'), (User.user_permissions.through, 'user_id')):
            for owner_id in through.objects.filter(permission_id=old.pk).values_list(owner, flat=True):
                through.objects.get_or_create(**{owner: owner_id, 'permission_id': new.pk})
            through.objects.filter(permission_id=old.pk).delete()
        old.delete()


class Migration(migrations.Migration):

    dependencies = [
        ('base', '0007_alter_formfield_choices_and_more'),
        ('wagtailcore', '0098_apitoken'),
        ('contenttypes', '0002_remove_content_type_name'),
        ('auth', '0012_alter_user_first_name_max_length'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.RunPython(rename_permissions, migrations.RunPython.noop),
    ]
