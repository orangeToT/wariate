from django import forms
from django.forms import inlineformset_factory

from .models import JobTable, Job


class JobTableForm(forms.ModelForm):
    class Meta:
        model = JobTable
        fields = "__all__"


class MemberImportForm(forms.Form):
    name_list = forms.CharField(
        label="メンバー名リスト",
        widget=forms.Textarea(
            attrs={
                "placeholder": """メンバー名を改行区切りで入力してください。
A120佐藤
B130田中
A121熊野"""
            }
        ),
    )


class JobForm(forms.ModelForm):
    temp_group_id = forms.CharField(
        label="同時開催グループ",
        required=False,
        help_text="同時開催する仕事同士には同じ文字(例: 'A', '1')を入力してください。",
        widget=forms.TextInput(
            attrs={"class": "form-control group-id-input", "placeholder": "グループID"}
        ),
    )
    sub_job_group = forms.MultipleChoiceField(widget=forms.SelectMultiple)

    class Meta:
        model = Job
        exclude = ["job_table", "sub_job"]
        widgets = {
            "start_datetime": forms.DateTimeInput(attrs={"type": "datetime-local"}),
            "end_datetime": forms.DateTimeInput(attrs={"type": "datetime-local"}),
        }


JobFormSet = inlineformset_factory(
    parent_model=JobTable, model=Job, form=JobForm, extra=1, can_delete=True
)
