import mimetypes

from django.http import FileResponse, Http404


def document_response(document):
    """Stream an uploaded document. Callers must have already checked authorisation."""
    try:
        handle = document.file.open("rb")
    except (FileNotFoundError, ValueError):
        raise Http404("Document file is missing.")
    content_type = mimetypes.guess_type(document.original_name or document.file.name)[0] or "application/octet-stream"
    return FileResponse(handle, as_attachment=True, filename=document.original_name or "document", content_type=content_type)
