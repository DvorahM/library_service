"""
Utility functions for parsing XML requests and building XML responses.
"""
import xml.etree.ElementTree as ET
from django.http import HttpResponse


def xml_response(data: dict, status: int = 200) -> HttpResponse:
    """
    Convert a Python dict to an XML HttpResponse.
    Example input:  {'book': {'id': 1, 'title': 'Django'}}
    """
    root_tag = list(data.keys())[0]
    root = ET.Element(root_tag)
    _dict_to_xml(root, data[root_tag])
    xml_str = ET.tostring(root, encoding='unicode', xml_declaration=False)
    xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_str
    return HttpResponse(xml_str, content_type='application/xml', status=status)


def xml_error(message: str, status: int = 400) -> HttpResponse:
    """Return a standardised XML error response."""
    root = ET.Element('error')
    msg_el = ET.SubElement(root, 'message')
    msg_el.text = str(message)
    code_el = ET.SubElement(root, 'status_code')
    code_el.text = str(status)
    xml_str = ET.tostring(root, encoding='unicode')
    xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_str
    return HttpResponse(xml_str, content_type='application/xml', status=status)


def parse_xml_body(request) -> dict:
    """
    Parse the XML request body and return a flat dict of tag->text values.
    Raises ValueError if body is empty or malformed.
    """
    body = request.body
    if not body:
        raise ValueError("Request body is empty.")
    try:
        root = ET.fromstring(body)
    except ET.ParseError as e:
        raise ValueError(f"Invalid XML: {e}")
    result = {}
    for child in root:
        result[child.tag] = child.text
    return result


def book_to_dict(book) -> dict:
    """Serialize a Book model instance to a dict suitable for xml_response."""
    return {
        'id': str(book.id),
        'title': book.title,
        'author': book.author,
        'genre': book.genre,
        'published_year': str(book.published_year),
        'isbn': book.isbn,
        'created_at': book.created_at.isoformat(),
        'updated_at': book.updated_at.isoformat(),
    }


def books_list_to_xml(books) -> HttpResponse:
    """Serialize a queryset of books to an XML list response."""
    root = ET.Element('books')
    root.set('count', str(len(books)))
    for book in books:
        book_el = ET.SubElement(root, 'book')
        _dict_to_xml(book_el, book_to_dict(book))
    xml_str = ET.tostring(root, encoding='unicode')
    xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + xml_str
    return HttpResponse(xml_str, content_type='application/xml', status=200)


# ── private helpers ──────────────────────────────────────────────────────────

def _dict_to_xml(parent: ET.Element, data):
    """Recursively convert a dict/list/scalar into XML child elements."""
    if isinstance(data, dict):
        for key, value in data.items():
            child = ET.SubElement(parent, str(key))
            _dict_to_xml(child, value)
    elif isinstance(data, list):
        for item in data:
            item_el = ET.SubElement(parent, 'item')
            _dict_to_xml(item_el, item)
    else:
        parent.text = str(data) if data is not None else ''
