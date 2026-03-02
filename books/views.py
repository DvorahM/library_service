from django.shortcuts import render

# Create your views here.
import xml.etree.ElementTree as ET
from django.http import HttpResponse
from django.views import View
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from .models import Book


# ── Helpers ──────────────────────────────────────────────────────────────────

def xml_response(data, status=200):
    root_tag = list(data.keys())[0]
    root = ET.Element(root_tag)
    dict_to_xml(root, data[root_tag])
    xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode')
    return HttpResponse(xml_str, content_type='application/xml', status=status)

def xml_error(message, status=400):
    root = ET.Element('error')
    ET.SubElement(root, 'message').text = str(message)
    ET.SubElement(root, 'status_code').text = str(status)
    xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode')
    return HttpResponse(xml_str, content_type='application/xml', status=status)

def dict_to_xml(parent, data):
    if isinstance(data, dict):
        for key, value in data.items():
            child = ET.SubElement(parent, str(key))
            dict_to_xml(child, value)
    else:
        parent.text = str(data) if data is not None else ''

def parse_xml_body(request):
    if not request.body:
        raise ValueError("Request body is empty.")
    try:
        root = ET.fromstring(request.body)
    except ET.ParseError as e:
        raise ValueError(f"Invalid XML: {e}")
    return {child.tag: child.text for child in root}

def book_to_dict(book):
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


# ── Views ─────────────────────────────────────────────────────────────────────

@method_decorator(csrf_exempt, name='dispatch')
class BookListView(View):

    def get(self, request):
        books = Book.objects.all()
        root = ET.Element('books')
        root.set('count', str(books.count()))
        for book in books:
            book_el = ET.SubElement(root, 'book')
            dict_to_xml(book_el, book_to_dict(book))
        xml_str = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding='unicode')
        return HttpResponse(xml_str, content_type='application/xml', status=200)

    def post(self, request):
        try:
            data = parse_xml_body(request)
        except ValueError as e:
            return xml_error(str(e), 400)

        required = ['title', 'author', 'genre', 'published_year', 'isbn']
        missing = [f for f in required if not data.get(f)]
        if missing:
            return xml_error(f"Missing required fields: {', '.join(missing)}", 400)

        try:
            year = int(data['published_year'])
        except ValueError:
            return xml_error("published_year must be an integer.", 400)

        if Book.objects.filter(isbn=data['isbn']).exists():
            return xml_error(f"A book with ISBN '{data['isbn']}' already exists.", 409)

        book = Book.objects.create(
            title=data['title'],
            author=data['author'],
            genre=data['genre'],
            published_year=year,
            isbn=data['isbn'],
        )
        return xml_response({'book': book_to_dict(book)}, status=201)


@method_decorator(csrf_exempt, name='dispatch')
class BookDetailView(View):

    def get_book(self, book_id):
        try:
            return Book.objects.get(pk=book_id), None
        except Book.DoesNotExist:
            return None, xml_error(f"Book with id={book_id} not found.", 404)

    def get(self, request, book_id):
        book, err = self.get_book(book_id)
        if err:
            return err
        return xml_response({'book': book_to_dict(book)})

    def put(self, request, book_id):
        book, err = self.get_book(book_id)
        if err:
            return err
        try:
            data = parse_xml_body(request)
        except ValueError as e:
            return xml_error(str(e), 400)

        if 'title' in data:
            book.title = data['title']
        if 'author' in data:
            book.author = data['author']
        if 'genre' in data:
            book.genre = data['genre']
        if 'published_year' in data:
            try:
                book.published_year = int(data['published_year'])
            except ValueError:
                return xml_error("published_year must be an integer.", 400)
        if 'isbn' in data:
            if Book.objects.filter(isbn=data['isbn']).exclude(pk=book_id).exists():
                return xml_error(f"ISBN '{data['isbn']}' already exists.", 409)
            book.isbn = data['isbn']

        book.save()
        return xml_response({'book': book_to_dict(book)})

    def delete(self, request, book_id):
        book, err = self.get_book(book_id)
        if err:
            return err
        book.delete()
        return xml_response({'result': {
            'message': f'Book with id={book_id} deleted successfully.',
            'id': str(book_id),
        }})