"""Checks the Centres of Research pages built from the shared centre template against the official copies.
Run from the repo root: python -m unittest discover tools/cor -p "test_centre.py" """
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import centre  # noqa: E402


def body(name):
    s = centre.page(name)
    return s[s.index('id="ipBody"'):s.index("ip-foot")]


def in_order(test, b, order):
    """Each text appears after the one before it."""
    at = 0
    for t in order:
        i = b.find(t, at)
        test.assertNotEqual(i, -1, "%r not found after position %d" % (t, at))
        at = i + len(t)


class Bioinformatics(unittest.TestCase):
    B = body("BIC")

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Centre For Bioinformatics and Computational Biology",
            "funded by the Department of Biotechnology-Ministry of Science &amp; Technology-Government of India",
            "to define novel therapeutics.", ">Research Focus</h2>", "<li>Big Data Analysis</li>",
            "<li>Computer-Aided Drug Designing</li>", ">Principal Investigator and Coordinator</h2>", "Mukesh Kumar Gupta",
            ">Co-Principal Investigators &amp; Co-Coordinators</h2>", "Pankaj Kumar Sa", "Sambit Bakshi"])

    def test_people(self):
        self.assertEqual(self.B.count('<li class="cx-pp">'), 3)
        self.assertEqual(self.B.count('<ul class="cx-people cx-people--lead">'), 1)
        # the official card lists the PI's number twice; kept as official
        self.assertEqual(re.findall(r'href="tel:([^"]+)"', self.B), ["+916612462294"] * 2 + ["+916612462362", "+916612462371"])
        self.assertIn('href="mailto:PankajKSa@nitrkl.ac.in"', self.B)
        self.assertIn('<ul class="cor-tags">', self.B)
        self.assertEqual(len(re.findall(r"<li>", self.B[self.B.index("cor-tags"):])), 5)


class ComputerVision(unittest.TestCase):
    B = body("CVPR")

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Computer Vision &amp; Pattern Recognition", "Image has become convenient input",
            "integrating the developed methods with real world applications.", ">Research Focus</h2>",
            "<li>Visual Surveillance</li>", "<li>Action, Event, and Emotion Recognition</li>", "<li>Video Summarization</li>",
            "<li>Semantic Scene Segmentation</li>", ">Activities</h2>", "sponsored by SERB, Sept 2014 - Sept 2016.",
            "[ICACNI]", ">Datasets</h2>", 'available here. <a href="https://website.nitrkl.ac.in/CS/Datasets.aspx">View Datasets</a>',
            ">Principal Investigator and Coordinator</h2>", "Banshidhar Majhi",
            ">Co-Principal Investigators &amp; Co-Coordinators</h2>", "Samit Ari", "Bibhuti Bhusan Biswal", "Sambit Bakshi"])

    def test_counts(self):
        # the official two-column Research Focus becomes one row of 9 tags
        tags = self.B[self.B.index('<ul class="cor-tags">'):]
        self.assertEqual(len(re.findall(r"<li>", tags[:tags.index("</ul>")])), 9)
        self.assertEqual(self.B.count('<li class="cx-pp">'), 14)
        self.assertEqual(len(re.findall(r'href="tel:', self.B)), 15)  # the PI's number twice, as official


class TribalStudies(unittest.TestCase):
    B = body("CETS")

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Centre of Excellence for Tribal Studies", "declared as a Centre of Excellence for Tribal Studies",
            "Some of the criteria for selection of Centres of Excellence are:</p>",
            "<li>Excellent application-oriented research background of the Department.</li>",
            "<li>Appropriate networking with similar institutions.</li>", "sanctioned Rs. 1, 31, 66000/-",
            "betterment of the tribal communities of our country.</p>", ">Research Focus</h2>", "<li>Health and Education</li>",
            "<li>Impact of Tribal Sub-Plan Schemes on Tribal Communities</li>", ">Principal Investigator and Coordinator</h2>",
            "Seemita Mohanty", ">Co-Principal Investigators &amp; Co-Coordinators</h2>", "Ramakrishna Biswal",
            "Narayan Sethi", "Jalandhar Pradhan"])

    def test_counts(self):
        tags = self.B[self.B.index('<ul class="cor-tags">'):]
        self.assertEqual(len(re.findall(r"<li>", tags[:tags.index("</ul>")])), 8)
        self.assertEqual(self.B.count('<li class="cx-pp">'), 4)
        self.assertEqual(len(re.findall(r'href="tel:', self.B)), 3)  # the official PI card has no phone


class IndustrialElectronics(unittest.TestCase):
    B = body("CIER")

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Center of Industrial and Electronics and Robotics", "has been established in 2008",
            "University of Saskatchewan, Canada.</p>", ">Research Focus</h2>", "<li>Control of Flexible Robots</li>",
            "<li>Active Power Filtering</li>", "<li>Wide-area control design for power systems</li>",
            "<li>Control design algorithms for complex systems</li>", ">Major Research Facilities</h2>",
            "<li>Flexible Manipulators</li>", "<li>PLC Control-Elevator and Dual Conveyor Systems</li>",
            ">Ongoing Research Sponsors</h2>", "<li>DST</li>", "<li>DRDO, NRB</li>", "<li>CSIR</li>",
            ">International Collaborators</h2>", "Center for Intelligent Systems, University of Saskatchewan, Canada",
            ">Principal Investigator and Coordinator</h2>", "Asim Kumar Naskar",
            ">Co-Principal Investigators &amp; Co-Coordinators</h2>", "Pravat Kumar Ray", "Somnath Maity",
            "Dayal Ramakrushna Parhi", "Kishor Chandra Pati", "Susmita Das"])

    def test_counts(self):
        # the three official two-column lists of short items become rows of tags: 9, 9 and 7
        rows = re.findall(r'<ul class="cor-tags">(.*?)</ul>', self.B)
        self.assertEqual([r.count("<li>") for r in rows], [9, 9, 7])
        self.assertEqual(self.B.count('<li class="cx-pp">'), 12)  # the coordinator and 11 co-coordinators
        self.assertEqual(self.B.count('<ul class="cx-people cx-people--lead">'), 1)
        self.assertEqual(len(re.findall(r'href="tel:', self.B)), 11)  # Maity and Parhi list no phone
        self.assertEqual(len(re.findall(r'<img class="cx-pp-p" src="/media/docs/Faculty/Photo/', self.B)), 12)
        self.assertIn('href="mailto:rayp@nitrkl.ac.in"', self.B)

    def test_title_is_the_menu_name(self):
        s = centre.page("CIER")
        self.assertIn('<h1 id="ipTitle">Industrial Electronics &amp; Robotics</h1>', s)


class Nanomaterials(unittest.TestCase):
    B = body("CDNM")
    GROUPS = ["Modelling and Process Optimization", "Environmental and Chemical Technology", "Energy and Storage Technology",
              "Biomaterials and Biotechnology", "Bulked Nanostructured Materials", "Device and Product Development"]

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Centre for Nanomaterials", "was established in 2008",
            "Synthesis and characterization of functional nanomaterials.</p>", ">Objectives of CNM</h2>",
            "<li>To facilitate cutting edge research", "<li>To promote international and national collaborations",
            ">Principal Investigator and Coordinator</h2>", "Sasmita Mohapatra",
            ">Co-Principal Investigators &amp; Co-Coordinators</h2>",
            ">Modelling and Process Optimization</h3>", "Snehashish Chakraverty", "Mahendra Gattu",
            ">Environmental and Chemical Technology</h3>", "Priyabrat Dash", "Adhidesh S Kumawat",
            ">Energy and Storage Technology</h3>", "Supratim Giri", "Partha Saha",
            ">Biomaterials and Biotechnology</h3>", "Sudip Dasgupta", "Monalisa Mishra",
            ">Bulked Nanostructured Materials</h3>", "Manoj Masanta", "Sumit Kumar",
            ">Device and Product Development</h3>", "Jyoti Prakash Kar", "Mithun Biswas", "Sudip Kundu"])

    def test_groups_sit_under_the_co_coordinators(self):
        self.assertEqual(re.findall(r'<h3 class="cx-h3" id="[^"]+">([^<]+)</h3>', self.B), self.GROUPS)
        for g in self.GROUPS:
            self.assertNotIn(">%s</h2>" % g, self.B)
        self.assertEqual(self.B.count("<h2"), 3)  # Objectives, coordinator, co-coordinators

    def test_people(self):
        self.assertEqual(self.B.count('<li class="cx-pp">'), 38)  # 1 + 4 + 6 + 7 + 6 + 7 + 7, as official
        self.assertEqual(self.B.count('<ul class="cx-people cx-people--lead">'), 1)
        self.assertEqual(len(re.findall(r'<img class="cx-pp-p" src="/media/docs/Faculty/Photo/', self.B)), 38)
        off = centre.official("CDNM")
        self.assertEqual(len(re.findall(r'href="tel:', self.B)), len(re.findall(r"0661[ -]", off)))

    def test_photo_under_another_file_type(self):
        # the official page names 1181291.png; our site has the same faculty photo as 1181291.jpg (Mithun Biswas)
        self.assertRegex(self.B, r'src="/media/docs/Faculty/Photo/1181291\.jpg\.webp"[^>]*/></span>|'
                                 r'src="/media/docs/Faculty/Photo/1181291\.jpg\.webp"[^>]*/><div class="cx-pp-b"><b class="cx-pp-n">Mithun Biswas')


class PovertyAlleviation(unittest.TestCase):
    B = body("PARC")

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Poverty Alleviation Research Centre", "inter-disciplinary subjects – development economics",
            ">Mission</h2>", "<li>Play an instrumental role in identifying and eradicating poverty</li>",
            ">What we do</h2>", "We believe that poverty is the enemy of humanity.", "to understand poverty and inequality.",
            "This challenging research is of first of its kind", "to detect very granular behaviours.",
            "As an example, sample problems we may decide to identify can be:", "higher school drop-out rates",
            "than it does on others etc.", ">Patron</h2>", "(MCA, ’91)", "with focus on research and policy intervention.",
            ">Chairman</h2>", "Snehashish Chakraverty", ">Chief Patron</h2>", "Shri Venkata N. Peri",
            "LPCADS Principal, PricewaterhouseCoopers Advisory", ">Members</h2>", "Narayan Sethi"])

    def test_no_empty_heading(self):
        # the official page has an empty heading between Patron and Chairman; it is not a section
        self.assertNotRegex(self.B, r'<h2 class="cx-h2" id="[^"]+">\s*</h2>')
        self.assertEqual(self.B.count("<h2"), 6)

    def test_people(self):
        self.assertEqual(self.B.count('<li class="cx-pp">'), 3)
        self.assertEqual(self.B.count('<ul class="cx-people cx-people--lead">'), 1)
        self.assertIn('href="tel:+916612462713"', self.B)  # "0661 246-0661-246-2713" on the official card
        self.assertIn('<span class="cx-pp-p cx-pp-i" aria-hidden="true">VP</span>', self.B)  # no photo on our site
        self.assertEqual(len(re.findall(r'<img class="cx-pp-p" src="/media/docs/Faculty/Photo/', self.B)), 2)


class RenewableEnergy(unittest.TestCase):
    B = body("CRES")

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Centre Of Excellence On Renewable Energy Systems", "NPIU has funded Rs. 5 Crore",
            "Queen Mary University of London.</p>", ">Research Focus</h2>", "<li>Modeling of Photovoltaic Panel</li>",
            "<li>Development of Maximum Power Point Controllers for PV System</li>", ">Short Term Courses</h2>",
            "<li>Control of Renewable Power System, 28-29 Sep 2016</li>",
            "<li>Modelling and Control of Renewable Energy Sources, 3-8 June 2012</li>", ">Seminars/Conferences</h2>",
            "Recent Advances in Power Energy &amp; Control, 23-24 Nov 2013, Rourkela", ">Major Research Facilities</h2>",
            "<li>Wind Energy Control System Setup</li>", ">Ongoing Research Sponsors</h2>", "<li>DST</li>", "<li>AICTE</li>",
            ">International Collaborators</h2>", "<li>Queen Mary University of London</li>",
            ">Principal Investigator and Coordinator</h2>", "Dipti Patra", ">Investigators</h2>", "Monalisa Pattnaik",
            "Somnath Maity", "Anup Kumar Panda", ">Nodal Officer Finance</h2>", "Pravat Kumar Ray",
            ">Nodal Officer Procurement</h2>", "Susovon Samanta", ">Nodal Officer Academic</h2>", "Monalisa Pattnaik"])

    def test_counts(self):
        # short topic lists become tags; the dated courses and the seminar stay lists
        rows = re.findall(r'<ul class="cor-tags">(.*?)</ul>', self.B)
        self.assertEqual([r.count("<li>") for r in rows], [5, 3, 8, 1])
        courses = self.B[self.B.index(">Short Term Courses</h2>"):self.B.index(">Seminars/Conferences</h2>")]
        self.assertEqual(courses.count("<li>"), 5)
        self.assertNotIn("cor-tags", courses)
        self.assertEqual(self.B.count('<li class="cx-pp">'), 15)  # 1 + 11 + three nodal officers, as official
        self.assertEqual(len(re.findall(r'<img class="cx-pp-p" src="/media/docs/Faculty/Photo/', self.B)), 15)
        self.assertEqual(len(re.findall(r'href="tel:', self.B)), 15)  # the PI's number twice; Maity lists none

    def test_title(self):
        self.assertIn('<h1 id="ipTitle">Centre of Excellence on Renewable Energy Systems</h1>', centre.page("CRES"))


class SpaceTechnology(unittest.TestCase):
    B = body("STIC")
    PROPOSALS = "List of Approved Space Technology Development Proposals: Finalization stage (to be announced soon)"

    def test_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Space Technology Incubation Center", "‘ISRO-Space Technology Incubation Center’ (S-TIC)",
            "signed on 18th March 2021.</p>", "‘Aatmanirbhar Bharat Abhiyan’",
            "could be used in future space missions.</p>", self.PROPOSALS, "YUKTI Sanchita 2021",
            ">ISRO-STIC Coordinator / Nodal Officer</h2>", "Ananta Charan Pradhan"])

    def test_proposals_line_is_text_not_a_dead_link(self):
        # the official card links to "#", which opens nothing
        self.assertIn("<p>%s</p>" % self.PROPOSALS, self.B)
        self.assertNotIn('href="#"', self.B)

    def test_yukti_is_a_sized_document_card(self):
        self.assertIn('<a class="cx-doc" href="https://www.nitrkl.ac.in/docs/ResearchCentre/STIC/YUKTI_Sanchita_2021.pdf">'
                      '<span class="cx-doc-i" aria-hidden="true">PDF</span><span class="cx-doc-t">YUKTI Sanchita 2021</span>'
                      '<span class="cx-doc-m">Open the document (PDF, 3.6 MB)</span></a>', self.B)
        self.assertEqual(self.B.count("cx-fmeta"), 0)  # the size is given once, inside the card
        self.assertNotIn("<h4", self.B)

    def test_people(self):
        self.assertEqual(self.B.count('<li class="cx-pp">'), 1)
        self.assertEqual(self.B.count('<ul class="cx-people cx-people--lead">'), 1)
        self.assertEqual(len(re.findall(r'href="tel:', self.B)), 2)  # the same number twice, as official


def sub(rel):
    s = centre.sub_page(rel)
    return s[s.index('id="ipBody"'):s.index("ip-foot")]


class PublicHealthNutrition(unittest.TestCase):
    B = body("CEPH")

    def test_about_official_text_in_official_order(self):
        in_order(self, self.B, [
            "Welcome to</span> Centre of Excellence on Public Health Nutrition", "In collaboration with UNICEF",
            "especially in Odisha.</p>", ">Focus Areas</h2>", "<li>To conduct periodic situational analysis",
            "<li>Suggest and encourage research scholars", "<li>To facilitate regional and state level workshops",
            "particular emphasis on tribal and PVTG areas.</li>", "<li>Addressing research gaps through knowledge management.</li>"])
        self.assertNotIn("RELATED LINKS", self.B)  # the official side links are our side menu

    def test_team(self):
        b = sub("/Academic/CEPH_Team/")
        in_order(self, b, [
            ">Principal Investigator and Coordinator</h2>", "Jalandhar Pradhan", ">Members</h2>", "Tamal Reja",
            "Niranjan Bariyar", "Priyanka Singh", ">Advisory Committee Members</h2>", "Vikas Bhatia", "AIIMS, Bhubaneswar",
            "Virginius Xaxa", "Arvind Pandey", "Samir Narayan Chaudhuri", "Sayeed Unisa", "Sourav Bhattacharjee",
            "Dr. Soumen Ray", "UNICEF, Odisha"])
        self.assertEqual(b.count('<li class="cx-pp">'), 11)
        self.assertEqual(b.count('<ul class="cx-people cx-people--lead">'), 1)
        self.assertIn('src="/media/docs/Faculty/Photo/1090908.jpg.webp"', b)
        self.assertEqual(len(re.findall(r'href="tel:', b)), 5)  # the PI's number twice, as official
        self.assertIn('href="mailto:rejatamal@gmail.com"', b)

    def test_gallery(self):
        b = sub("/Academic/CEPH_Gallery/")
        self.assertIn(">Some initial steps</h2>", b)
        srcs = re.findall(r'<img[^>]+src="([^"]+)"', b)
        self.assertEqual(srcs, ["/media/assets/images/Academic/ResearchCentre/coephn/%d.png.webp" % i for i in range(1, 5)])
        alts = re.findall(r'<img[^>]+alt="([^"]*)"', b)
        self.assertTrue(all(len(a) > 20 and "Gallery Photo" not in a for a in alts), alts)  # says what each photo shows
        self.assertIn("Project Management for Public Health Nutrition", alts[1])

    def test_nutrition_data(self):
        b = sub("/Academic/Nutrition_Data/")
        self.assertIn(">Links to various public health nutrition data</h2>", b)
        self.assertIn("<caption", b)
        self.assertEqual(re.findall(r'<th scope="col">([^<]+)</th>', b), ["Sl. No.", "PHN Data", "URL"])
        rows = re.findall(r'<tr><td class="cx-n">(\d+)</td><td>([^<]+)</td><td><a [^>]*href="([^"]+)"', b)
        self.assertEqual([r[0] for r in rows], [str(i) for i in range(1, 10)])
        self.assertEqual(rows[0][1:], ("NFHS IV", "http://rchiips.org/nfhs/factsheet_NFHS-4.shtml"))  # no stray space
        self.assertEqual(rows[-1][1], "ASER 2018")

    def test_academic_collaboration(self):
        b = sub("/Academic/Academic_Collaboration/")
        in_order(self, b, ["<li>Doctoral fellowship programme", "<li>Postdoctoral fellowship programme",
                           "<li>Conduct short term training programmes", "<li>Bidding for other projects",
                           "<li>Offer nutrition related courses for undergraduate and post graduate courses.</li>"])

    def test_sub_pages_name_the_centre(self):
        # every centre's own pages (Public Health Nutrition, Steel Research): title and breadcrumb name the centre
        for rel, (name, _lede, _desc, parent) in centre.SUBPAGES.items():
            s = centre.sub_page(rel)
            top = centre.esc(centre.CENTRES[parent][0])
            self.assertIn("<title>%s | %s | NIT Rourkela</title>" % (centre.esc(name), top), s)
            self.assertIn('<li><a href="/Academic/%s/">%s</a></li><li aria-current="page">%s</li>'
                          % (parent, top, centre.esc(name)), s)
            self.assertIn('href="%s" aria-current="page">' % rel, s[s.index('<aside class="ip-side"'):s.index("</aside>")])
            self.assertEqual(s.count("<h1"), 1, rel)
            ids = re.findall(r'\bid="([^"]+)"', s)
            self.assertEqual(len(ids), len(set(ids)), rel)

    def test_written_sub_pages_are_current(self):
        for rel in centre.SUBPAGES:
            with open(os.path.join(centre.SITE, rel.strip("/"), "index.html"), encoding="utf8") as f:
                self.assertEqual(f.read(), centre.sub_page(rel), rel)


class SteelResearch(unittest.TestCase):
    B = body("SRC")
    EQUIP = "/media/assets/images/Academic/ResearchCentre/src/%d.jpg.webp"

    def test_home(self):
        in_order(self, self.B, [
            "Welcome to</span> Steel Research Centre</p>", "Over several decades, steel plays an important role",
            "prices reduction not only globally but in India also.</p>"])
        # the official coordinator card is empty (no name, photo, phone or email), so there is no coordinator section
        self.assertNotIn("Coordinator", self.B)
        self.assertNotIn("cx-pp", self.B)
        self.assertNotIn("<h2", self.B)

    def test_about_us(self):
        b = sub("/Academic/SRC_AboutUs/")
        in_order(self, b, [
            "<p>Over several decades, steel plays an important role", "<p>Amidst this competitive scenario",
            "<p>Maximum steel makers of India do not possess", "Rourkela is one of the significant steel cities in India.",
            "\u201cCoupled CFD-thermodynamic-kinetic simulation and physical modeling of basic oxygen steel making process\u201d",
            "Steel Development Fund, Ministry of Steel, Govt. of India.</p>"])
        self.assertNotIn("<h2", b)  # the official heading "About Us" is the page title

    def test_visions(self):
        b = sub("/Academic/SRC_Visions/")
        in_order(self, b, [
            ">Micro visions</h2>", "This broad vision of the centre includes following micro visions;",
            "<li>Nurture talent, foster team work", "<li>Work for developing leading edge solutions",
            ">Broader visions</h2>", "follows certain missions for materializing its broad vision",
            "<li>To carry out research and solve problems", "<li>To perform pioneering research"])
        self.assertEqual(re.findall(r"<h2[^>]*>([^<]+)</h2>", b), ["Micro visions", "Broader visions"])
        self.assertEqual(b.count("<li>"), 6)

    def test_groups(self):
        b = sub("/Academic/SRC_Groups/")
        items = re.findall(r"<li>([^<]+)</li>", b[b.index("<ol"):b.index("</ol>")])
        self.assertEqual(len(items), 10)
        self.assertEqual(items[0], "Syllabi structure, list of R &amp; D Labs and PG programme of steel tech.")
        self.assertEqual(items[-1], "Data management for quality")
        self.assertNotIn("<h2", b)

    def test_equipments(self):
        b = sub("/Academic/SRC_Equipments/")
        self.assertEqual(re.findall(r'<img[^>]+src="([^"]+)"', b), [self.EQUIP % i for i in range(1, 11)])
        alts = re.findall(r'<img[^>]+alt="([^"]*)"', b)
        self.assertEqual(len(set(alts)), 10)
        self.assertTrue(all(len(a) > 15 and "Gallery Photo" not in a for a in alts), alts)
        self.assertIn("Nova NanoSEM 450 scanning electron microscope", alts[9])
        self.assertNotIn("<h2", b)


class Shared(unittest.TestCase):
    def test_photos_are_local(self):
        for name in centre.CENTRES:
            for src in re.findall(r'<img[^>]+src="([^"]+)"', body(name)):
                self.assertTrue(os.path.exists(os.path.join(centre.SITE, src.lstrip("/"))), (name, src))

    def test_page_basics(self):
        for name, (title, *_rest) in centre.CENTRES.items():
            s = centre.page(name)
            self.assertEqual(s.count("<h1"), 1, name)
            self.assertIn("<title>%s | NIT Rourkela</title>" % centre.esc(title), s)
            self.assertIn('href="https://www.nitrkl.ac.in/Academic/%s/"' % name, s)
            ids = re.findall(r'\bid="([^"]+)"', s)
            self.assertEqual(len(ids), len(set(ids)), name)
            hs = [int(x) for x in re.findall(r"<h([2-6])", body(name))]
            self.assertTrue(all(b <= a + 1 for a, b in zip([1] + hs, hs)), name)

    def test_written_pages_are_current(self):
        for name in centre.CENTRES:
            with open(os.path.join(centre.SITE, "Academic", name, "index.html"), encoding="utf8") as f:
                self.assertEqual(f.read(), centre.page(name), name)


if __name__ == "__main__":
    unittest.main()
