from django import forms

from .models import AcquisitionCase, Document
from .validators import validate_upload


class CaseReviewForm(forms.Form):
    status = forms.ChoiceField(choices=AcquisitionCase.Status.choices)
    remarks = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 3}))
    proposed_compensation = forms.DecimalField(required=False, min_value=0, max_digits=14, decimal_places=2)

    def __init__(self, *args, case, **kwargs):
        super().__init__(*args, **kwargs)
        self.case = case
        self.initial.setdefault("status", case.status)
        self.initial.setdefault("proposed_compensation", case.proposed_compensation)

    def clean(self):
        cleaned = super().clean()
        status = cleaned.get("status")
        needs = {AcquisitionCase.Status.REJECTED, AcquisitionCase.Status.DOCUMENTS_REQUIRED}
        if status in needs and status != self.case.status and not (cleaned.get("remarks") or "").strip():
            self.add_error("remarks", "Remarks are required when rejecting a case or requesting documents.")
        return cleaned


class DocumentUploadForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ["document_type", "file"]

    def clean_file(self):
        file = self.cleaned_data["file"]
        validate_upload(file)
        return file


class DocumentVerifyForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ["verification_status", "review_remarks"]
        widgets = {"review_remarks": forms.Textarea(attrs={"rows": 2})}

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("verification_status") == Document.VerificationStatus.REJECTED and not (
            cleaned.get("review_remarks") or ""
        ).strip():
            self.add_error("review_remarks", "Remarks are required when rejecting a document.")
        return cleaned
