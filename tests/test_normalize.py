from grabber.core.normalize import html_to_markdown


def test_html_to_markdown_extracts_heading_and_text():
    html = "<h1>Title</h1><p>hello</p>"

    result = html_to_markdown(html)

    assert "Title" in result
    assert "hello" in result
