"""The page for an address that does not exist."""

from .shell import MENU, page


def write():
    links = "".join(f'<li><a href="{h}"><b>{t}</b></a></li>' for t, h in MENU)
    body = f"""<div class="wrap intro"><h1>This page is not accounted for</h1><p class="lead">The address does not exist, or the page has moved. Here is everything that is where it should be:</p></div>
<div class="wrap" style="padding-bottom:80px"><ul class="list" style="max-width:560px">{links}</ul></div>"""
    page("404", "Page not found", "The address does not exist, or the page has moved.", body)
