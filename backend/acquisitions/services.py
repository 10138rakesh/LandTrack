from .models import AcquisitionCase


def after_document_upload(case, user):
    """When a citizen supplies requested documents, send the case back into review."""
    if case.status == AcquisitionCase.Status.DOCUMENTS_REQUIRED:
        case.change_status(
            AcquisitionCase.Status.UNDER_REVIEW, user, remarks="Supporting document uploaded; case returned to review."
        )
