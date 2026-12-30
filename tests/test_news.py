"""Imágenes de las noticias."""
from backend.integrations import parse_feed


def test_news_media_image_and_no_local_image():
    xml=b'''<rss xmlns:media="http://search.yahoo.com/mrss/"><channel>
       <item><title>Noticia A</title><link>https://ejemplo.es/noticia-a</link>
       <media:thumbnail url="https://fotos.ejemplo.es/pic.jpg" /></item>
       <item><title>Noticia B</title><link>https://ejemplo.es/noticia-b</link>
       <enclosure url="http://127.0.0.1/admin" type="image/jpeg"/></item>
       </channel></rss>'''
    news=parse_feed(xml,'Diario')
    assert news[0]['image']=='https://fotos.ejemplo.es/pic.jpg'
    assert news[1]['image'] is None
