from django.contrib import admin
from .models import Activity, Note, Attachment

admin.site.register(Activity)
admin.site.register(Note)
admin.site.register(Attachment)