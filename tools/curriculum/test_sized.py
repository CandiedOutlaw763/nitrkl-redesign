"""GIGW 5.1.6: every download on our pages says its format and size."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import filesizes  # noqa: E402
import shell  # noqa: E402

LOCAL = "/docs/CEP/CS/09102026153012891B.pdf"


class Sized(unittest.TestCase):
    def test_local_file_gets_format_and_size(self):
        out = shell.sized('<p><a href="%s">Brochure</a></p>' % LOCAL)
        n = os.path.getsize(os.path.join(filesizes.SITE, LOCAL.lstrip("/")))
        self.assertIn('Brochure<span class="cx-fmeta"> (PDF, %s)</span></a>' % filesizes.human(n), out)

    def test_cached_official_file(self):
        url, n = next((u, v) for u, v in filesizes.cache().items() if isinstance(v, int) and u.endswith(".pdf"))
        self.assertIn("(PDF, %s)" % filesizes.human(n), shell.sized('<a href="%s">Form</a>' % url))

    def test_links_that_already_say_it_and_pages_are_left_alone(self):
        for s in ('<a href="%s">Brochure (PDF, 1.2 MB)</a>' % LOCAL, '<a href="%s" data-meta="PDF, 3 MB">B</a>' % LOCAL,
                  '<a href="%s">B</a> <span>(PDF, 3 MB)</span>' % LOCAL, '<a href="/CS/">Computer Science</a>',
                  '<a href="mailto:a@nitrkl.ac.in">Mail</a>'):
            self.assertEqual(shell.sized(s), s)

    def test_sizes_read_like_people_write_them(self):
        self.assertEqual(filesizes.human(49085), "48 KB")
        self.assertEqual(filesizes.human(8038395), "7.7 MB")
        self.assertEqual(filesizes.kind("https://x/a/b.PDF?x=1"), "PDF")
        self.assertIsNone(filesizes.kind("https://x/a/b.html"))


if __name__ == "__main__":
    unittest.main()


class Thumbs(unittest.TestCase):
    def test_heavy_people_photo_becomes_a_light_copy(self):
        src = "/media/docs/Faculty/Photo/1070858.jpeg.webp"  # 221 KB
        out = shell.thumbs('<img src="%s" alt="" width="240" height="280"/>' % src)
        self.assertIn('src="/media/docs/Faculty/Photo/1070858.jpeg.thumb.webp"', out)
        self.assertLess(os.path.getsize(os.path.join(filesizes.SITE, "media/docs/Faculty/Photo/1070858.jpeg.thumb.webp")), 100 * 1024)
        self.assertTrue(os.path.exists(os.path.join(filesizes.SITE, src.lstrip("/"))))  # the original stays

    def test_light_or_wide_pictures_are_left_alone(self):
        for s in ('<img src="/media/assets/images/about.jpg.webp" alt=""/>',
                  '<img src="/media/assets/images/events/LGEvents/TIIR.png.webp" alt="" width="640"/>'):
            self.assertEqual(shell.thumbs(s), s)


class LeaveSite(unittest.TestCase):
    """GIGW 5.4.4: a link to a site outside government gets the outside-link class (layout.js asks before leaving)."""
    def test_non_government_link_gets_the_class(self):
        self.assertEqual(shell.outside('<a href="https://www.buddy4study.com/x">Buddy4Study</a>'),
                         '<a class="outside-link" href="https://www.buddy4study.com/x">Buddy4Study</a>')
        self.assertEqual(shell.outside('<a class="cx-btn" href="https://doi.org/10.1/a">DOI</a>'),
                         '<a class="cx-btn outside-link" href="https://doi.org/10.1/a">DOI</a>')

    def test_government_internal_and_marked_links_are_left_alone(self):
        for s in ('<a href="https://www.nitrkl.ac.in/docs/a.pdf">x</a>', '<a href="https://scholarships.gov.in/">x</a>',
                  '<a href="/Academic/">x</a>', '<a class="outside-link" href="https://x.org/">x</a>'):
            self.assertEqual(shell.outside(s), s)
