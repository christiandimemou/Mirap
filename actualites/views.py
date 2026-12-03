"""P10 Actualités et communiqués · P11 Médiathèque · P12 Documents officiels."""

from django.core.paginator import Paginator
from django.http import FileResponse, Http404
from django.utils.text import slugify
from django.shortcuts import get_object_or_404, render

from core.models import Alert

from .models import Album, Article, FactCheck, OfficialDocument, Video


def article_list(request):
    articles = Article.objects.published()
    params = {"categorie": request.GET.get("categorie", ""), "nature": request.GET.get("nature", "")}
    if params["categorie"]:
        articles = articles.filter(category=params["categorie"])
    if params["nature"]:
        articles = articles.filter(kind=params["nature"])
    page = Paginator(articles, 9).get_page(request.GET.get("page"))
    return render(request, "actualites/list.html", {
        "page_obj": page,
        "filters": params,
        "categories": Article.Category.choices,
        "kinds": Article.Kind.choices,
    })


def communiques(request):
    """Communiqués officiels datés + archive des alertes passées."""
    releases = Paginator(Article.objects.published().filter(kind=Article.Kind.RELEASE), 15).get_page(
        request.GET.get("page")
    )
    past_alerts = Alert.objects.exclude(pk__in=Alert.objects.active().values("pk")).order_by("-start_at")[:30]
    return render(request, "actualites/communiques.html", {"page_obj": releases, "past_alerts": past_alerts})


def article_detail(request, slug):
    article = get_object_or_404(Article.objects.published(), slug=slug)
    related = Article.objects.published().filter(category=article.category).exclude(pk=article.pk)[:3]
    return render(request, "actualites/detail.html", {
        "article": article,
        "related": related,
        "share_url": request.build_absolute_uri(article.get_absolute_url()),
    })


def documents(request):
    docs = OfficialDocument.objects.published()
    params = {"categorie": request.GET.get("categorie", ""), "annee": request.GET.get("annee", "")}
    if params["categorie"]:
        docs = docs.filter(category=params["categorie"])
    if params["annee"].isdigit():
        docs = docs.filter(year=int(params["annee"]))
    return render(request, "actualites/documents.html", {
        "documents": docs,
        "filters": params,
        "categories": OfficialDocument.Category.choices,
        "years": OfficialDocument.objects.published().values_list("year", flat=True).distinct().order_by("-year"),
    })


def document_download(request, pk):
    """Télécharge un document officiel publié, sous un nom de fichier lisible."""
    doc = get_object_or_404(OfficialDocument.objects.published(), pk=pk)
    try:
        handle = doc.file.open("rb")
    except (FileNotFoundError, ValueError):
        raise Http404
    filename = f"MIRAP-{slugify(doc.title)[:80] or doc.pk}-{doc.year}.pdf"
    return FileResponse(handle, as_attachment=True, filename=filename, content_type="application/pdf")


def mediatheque(request):
    return render(request, "actualites/mediatheque.html", {
        "albums": Album.objects.published()[:24],
        "videos": Video.objects.published()[:12],
    })


def album_detail(request, slug):
    album = get_object_or_404(Album.objects.published().prefetch_related("photos"), slug=slug)
    return render(request, "actualites/album_detail.html", {"album": album})


def fact_checks(request):
    """Vrai ou Faux : vérifications publiées par la MIRAP."""
    items = Paginator(FactCheck.objects.published().select_related("article"), 12).get_page(request.GET.get("page"))
    return render(request, "actualites/factchecks.html", {"page_obj": items})
