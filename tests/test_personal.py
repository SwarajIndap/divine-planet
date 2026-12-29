import unittest
from divine.personal import report, windows, E, hierarchy, kp, saturn, PHASE

D=dict(local_datetime="2005-10-22T09:00",timezone="Asia/Kolkata",latitude=19.076,
       longitude=72.8777,reading_date="2026-12-30",name="Test")

class Personal(unittest.TestCase):
    def test_kp(self):
        self.assertEqual(hierarchy(0),["Mars","Ketu","Ketu","Ketu"])
        self.assertEqual(hierarchy(2800/3600)[2:],["Venus","Venus"])
        self.assertEqual(hierarchy(360),hierarchy(0))
        self.assertEqual(hierarchy(360/27)[1],"Venus")
        rows,planets,links,lords=kp(D)
        self.assertEqual([len(x) for x in (rows,planets,links,lords)],[12]*4)
        self.assertNotEqual(kp(dict(D,local_datetime="2005-10-22T15:00"))[0],rows)

    def test_booklet(self):
        c=E.calculate_chart(D)
        w=list(windows(c["julian_day_ut"],"lahiri"))
        self.assertEqual(len(w),15)
        cur=w[1::3]
        self.assertEqual([x[1] for x in cur],["Gemini (Mithuna)","Krishna Panchami","Mrigashira","Parigha","Taitila"])
        for (_,_,a,b,_),end in zip(cur,["24 15:10","22 14:22","22 17:21","22 19:54","22 14:22"]):
            self.assertTrue(a<=c["julian_day_ut"]<b)
            t=E.jd_to_utc(b).astimezone(E.zone(D["timezone"]))
            self.assertEqual(t.day,int(end[:2]))
            self.assertLess(abs(t.hour*3600+t.minute*60+t.second-int(end[3:5])*3600-int(end[6:])*60),65)

    def test_stability(self):
        a=report(D)["html"]
        self.assertEqual(a,report(D)["html"])
        b=report(dict(D,reading_date="2037-12-31"))["html"]
        self.assertNotEqual(a.split("</article>")[0],b.split("</article>")[0])
        self.assertEqual(a.split("</article>")[1].split("<h3>KP themes")[0],b.split("</article>")[1].split("<h3>KP themes")[0])
        other=report(dict(D,name="<x>",local_datetime="1991-06-12T22:45",timezone="Europe/London",latitude=51.51,longitude=-0.13))["html"]
        self.assertIn("&lt;x&gt;",other)
        self.assertNotIn("<x>",other)
        self.assertNotEqual(a.split("<svg")[1].split("</svg>")[0],other.split("<svg")[1].split("</svg>")[0])

    def test_dates(self):
        with self.assertRaises(ValueError): report(dict(D,reading_date="2005-10-21"))
        with self.assertRaises(ValueError): report(dict(D,reading_date="2130-11-01"))
        c=E.calculate_chart(D)
        for n,a,b in saturn(c["julian_day_ut"],"lahiri",2):
            self.assertGreater(b,a)
            self.assertEqual(PHASE[(E.sign_of(E.positions((a+b)/2)["Saturn"][0])-2)%12+1],n)

