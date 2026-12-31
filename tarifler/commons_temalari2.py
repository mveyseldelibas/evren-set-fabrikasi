"""Commons fotoğraf temaları, ikinci takım (01.01.2027). Biçim commons_temalari ile aynıdır; burada her sınıf satırı
(ad, Türkçe ad, Commons kategorileri, görüntü denetimi için İngilizce tarif) dörtlüsüdür. Kuyruğa giriş yine commons_temalari.SIRADA ile olur.
"""
ORTAK_YASAK = (r"models? of|scale models?|miniatures?|toys?|lego|drawings?|diagrams?|paintings?|posters?|postcards?|stamps?|logos?|icons?|maps? of|plans? of|"
               r"interiors?|cockpits?|cabs? of|parts of|details? of|accidents?|collisions?|wrecks?|fires? (in|at)|people|persons|workers?|drivers?|signs?\b|plaques?|renders?|renderings?")


def _t(ad, aciklama, neden, amac, model_adi, kalip, siniflar, alakasiz, ilk, sinirlar, yasak="", derinlik=3, eski=False):
    return {"tema": {"ele_sepya": not eski, "ele_beyaz_sayfa": True, "ad": ad + " (Wikimedia Commons)", "aciklama": aciklama, "neden": neden, "amac": amac,
                     "model_adi": model_adi, "yasak": ORTAK_YASAK + ("|" + yasak if yasak else ""), "derinlik": derinlik,
                     "siniflar": [{"ad": a, "tr": tr, "kategoriler": ["Category:" + k for k in kat.split("|")]} for a, tr, kat, _ in siniflar], "sinirlar": sinirlar},
            "denetim": (kalip, {a: en for a, _, _, en in siniflar}, alakasiz, ilk)}


IKINCI = {
    "commons_rayli_tasitlar": _t(
        "Raylı ve Kablolu Taşıt Türleri Fotoğrafları",
        "Buharlı ve dizel lokomotif, tramvay, metro treni, monoray, füniküler, gondol teleferik ve drezin fotoğrafları ve taşıt türü etiketi.",
        "Demiryolu ve toplu taşıma arşivlerindeki etiketsiz fotoğrafları türe göre ayırmak ve ulaşım envanterinde hat türünü fotoğraftan önermek için.",
        "Kentte ve hatta sık görülen, dış görünümüyle ayrılan raylı ve kablolu taşıtlar seçildi.", "tr-rayli-tasit-commons-yolo11s-cls", "a photo of {}",
        [("buharli_lokomotif", "Buharlı lokomotif", "Steam locomotives", "a steam locomotive"), ("dizel_lokomotif", "Dizel lokomotif", "Diesel locomotives", "a diesel locomotive"),
         ("tramvay", "Tramvay", "Trams", "a tram in a city street"), ("metro_treni", "Metro treni", "Rapid transit trains", "a metro subway train"),
         ("monoray", "Monoray", "Monorails", "a monorail train on an elevated beam"), ("funikuler", "Füniküler", "Funiculars", "a funicular railway car on a slope"),
         ("gondol_teleferik", "Gondol teleferik", "Gondola lifts", "a gondola lift cable car cabin"), ("drezin", "Drezin", "Handcars", "a railway handcar or draisine")],
        ["a railway station building", "an empty railway track", "a bus", "a ship"], 3, ["Metro treni ile tramvay bazı kentlerde aynı araçtır.", "Fotoğrafların çoğu Avrupa ve Doğu Asya'dandır."]),
    "commons_kopru_turleri": _t(
        "Köprü Türleri Fotoğrafları",
        "Asma, eğik askılı, taş kemer, kafes kirişli, üstü kapalı, açılır (baskül), döner, duba ve ip köprü ile demiryolu viyadüğü fotoğrafları ve köprü türü etiketi.",
        "Köprü envanterinde taşıyıcı sistem türünü fotoğraftan önermek ve bakım arşivlerini türe göre sıralamak için.",
        "Taşıyıcı sistemi ya da çalışma biçimi dışarıdan görülebilen köprü türleri seçildi.", "tr-kopru-turu-commons-yolo11s-cls", "a photo of {}",
        [("asma_kopru", "Asma köprü", "Suspension bridges", "a suspension bridge with main cables"), ("egik_askili", "Eğik askılı köprü", "Cable-stayed bridges", "a cable-stayed bridge"),
         ("tas_kemer", "Taş kemer köprü", "Stone arch bridges", "a stone arch bridge"), ("kafes_kiris", "Kafes kirişli köprü", "Truss bridges", "a steel truss bridge"),
         ("ustu_kapali", "Üstü kapalı ahşap köprü", "Covered bridges", "a wooden covered bridge"), ("baskul", "Açılır (baskül) köprü", "Bascule bridges", "a bascule drawbridge"),
         ("doner", "Döner köprü", "Swing bridges", "a swing bridge over a canal"), ("duba", "Duba (yüzer) köprü", "Pontoon bridges", "a floating pontoon bridge"),
         ("ip_kopru", "İp köprü", "Rope bridges", "a rope footbridge"), ("demiryolu_viyadugu", "Demiryolu viyadüğü", "Railway viaducts", "a tall railway viaduct with many arches")],
        ["a river without a bridge", "a city skyline", "a road", "a building"], 4, ["Bir köprü birden çok türe girebilir (kafes kirişli açılır köprü gibi)."]),
    "commons_enerji_yapilari": _t(
        "Enerji Yapıları Fotoğrafları",
        "Rüzgâr türbini, soğutma kulesi, elektrik direği, nükleer santral, petrol platformu, gazometre, trafo merkezi, rafineri, helyostat ve elektrikli araç şarj istasyonu fotoğrafları.",
        "Enerji altyapısı envanterinde sahadan gelen fotoğrafları yapı türüne göre etiketlemek için.",
        "Üretim, iletim ve depolama zincirinde görünümüyle ayrılan yapılar seçildi.", "tr-enerji-yapisi-commons-yolo11s-cls", "a photo of {}",
        [("ruzgar_turbini", "Rüzgâr türbini", "Wind turbines", "a wind turbine"), ("sogutma_kulesi", "Soğutma kulesi", "Cooling towers", "a power plant cooling tower"),
         ("elektrik_diregi", "Yüksek gerilim direği", "Electricity pylons", "an electricity pylon with power lines"), ("nukleer_santral", "Nükleer santral", "Nuclear power plants", "a nuclear power plant with reactor domes"),
         ("petrol_platformu", "Petrol platformu", "Oil platforms", "an offshore oil platform"), ("gazometre", "Gazometre", "Gasometers", "a gasometer gas holder"),
         ("trafo_merkezi", "Trafo merkezi", "Electrical substations", "an electrical substation with transformers"), ("rafineri", "Petrol rafinerisi", "Oil refineries", "an oil refinery with pipes and columns"),
         ("helyostat", "Helyostat (güneş aynası)", "Heliostats", "heliostat solar mirrors"), ("sarj_istasyonu", "Elektrikli araç şarj istasyonu", "Electric vehicle charging stations|Charging stations", "an electric car charging station")],
        ["an empty field", "a control room", "an office building", "a car on a road"], 3, ["Nükleer santral ile soğutma kulesi aynı karede birlikte görünebilir."]),
    "commons_ozel_gorev_tasitlari": _t(
        "Otobüs ve Hizmet Araçları Fotoğrafları",
        "Ambulans, itfaiye aracı, iki katlı otobüs, körüklü otobüs, troleybüs, karavan, okul otobüsü, kar küreme aracı, çekici ve çöp kamyonu fotoğrafları.",
        "Belediye ve ulaşım arşivlerinde araç fotoğraflarını türe göre ayırmak için.", "Kent hizmetinde kullanılan ve görünümüyle ayrılan araçlar seçildi.",
        "tr-hizmet-araci-commons-yolo11s-cls", "a photo of {}",
        [("ambulans", "Ambulans", "Ambulances", "an ambulance vehicle"), ("itfaiye", "İtfaiye aracı", "Fire engines", "a fire engine truck"), ("iki_katli_otobus", "İki katlı otobüs", "Double-decker buses", "a double-decker bus"),
         ("koruklu_otobus", "Körüklü otobüs", "Articulated buses", "an articulated bendy bus"), ("troleybus", "Troleybüs", "Trolleybuses", "a trolleybus with overhead poles"), ("karavan", "Motokaravan", "Motorhomes", "a motorhome camper van"),
         ("okul_otobusu", "Okul otobüsü", "School buses", "a yellow school bus"), ("kar_kureme", "Kar küreme aracı", "Snowplows", "a snowplow truck"), ("cekici", "Çekici", "Tow trucks", "a tow truck"),
         ("cop_kamyonu", "Çöp kamyonu", "Waste collection vehicles", "a garbage truck")],
        ["a private car", "a street without vehicles", "a building"], 3, ["Körüklü otobüs ile troleybüs aynı araçta birleşebilir.", "Araçların boyası ülkeye göre değişir."], yasak=r"military|army|wars?\b|railway|locomotive|hospital"),
    "commons_bulut_turleri": _t(
        "Bulut Türleri Fotoğrafları",
        "Sirüs, altokümülüs, stratokümülüs, stratüs, sirokümülüs, sirrostratüs, altostratüs, kümülonimbus, mammatus, merceksi ve gece parlayan bulut fotoğrafları ve tür etiketi.",
        "Yerden çekilmiş gökyüzü fotoğraflarını bulut türüne göre ön elemeden geçirmek; okul ve gönüllü gözlem çalışmalarında tür önermek için.",
        "Dünya Meteoroloji Örgütü sınıflamasındaki temel türler ile kolay tanınan özel biçimler seçildi.", "tr-bulut-turu-commons-yolo11s-cls", "a photo of {} in the sky",
        [("sirus", "Sirüs", "Cirrus clouds", "thin wispy cirrus clouds"), ("altokumulus", "Altokümülüs", "Altocumulus clouds", "patchy altocumulus clouds"), ("stratokumulus", "Stratokümülüs", "Stratocumulus clouds", "lumpy grey stratocumulus clouds"),
         ("stratus", "Stratüs", "Stratus clouds", "a low flat grey stratus cloud layer"), ("sirokumulus", "Sirokümülüs", "Cirrocumulus clouds", "tiny rippled cirrocumulus clouds"), ("sirrostratus", "Sirrostratüs", "Cirrostratus clouds", "a thin cirrostratus veil with a halo"),
         ("altostratus", "Altostratüs", "Altostratus clouds", "a grey altostratus cloud sheet"), ("kumulonimbus", "Kümülonimbus", "Cumulonimbus clouds", "a towering cumulonimbus storm cloud"), ("mammatus", "Mammatus", "Mammatus clouds", "hanging mammatus clouds"),
         ("merceksi", "Merceksi (lentiküler) bulut", "Lenticular clouds", "a lens-shaped lenticular cloud"), ("gece_parlayan", "Gece parlayan bulut", "Noctilucent clouds", "glowing noctilucent clouds at night")],
        ["a satellite image of clouds", "a forest", "a chart"], 7, ["Bir gökyüzü karesinde birden çok bulut türü bulunabilir; etiket yükleyenin verdiği türdür.", "Sirrostratüs, altostratüs ve stratüs birbirine çok yakın görünür."], yasak=r"satellite|from space|from aircraft|radar"),
    "commons_kule_yapilari": _t(
        "Kule ve Değirmen Yapıları Fotoğrafları",
        "Deniz feneri, su kulesi, yel değirmeni, su değirmeni, çan kulesi, gözetleme kulesi, tahıl silosu, baca, pagoda ve su çarkı fotoğrafları ve yapı türü etiketi.",
        "Haritadaki nokta yapıların türünü fotoğraftan önermek ve kültürel miras fotoğraflarını ayırmak için.", "Siluetiyle ayrılan yüksek ya da kendine özgü yapılar seçildi.",
        "tr-kule-yapi-commons-yolo11s-cls", "a photo of {}",
        [("deniz_feneri", "Deniz feneri", "Lighthouses", "a lighthouse"), ("su_kulesi", "Su kulesi", "Water towers", "a water tower"), ("yel_degirmeni", "Yel değirmeni", "Windmills", "a traditional windmill"), ("su_degirmeni", "Su değirmeni", "Watermills", "a watermill building"),
         ("can_kulesi", "Çan kulesi", "Bell towers", "a bell tower"), ("gozetleme_kulesi", "Gözlem kulesi", "Observation towers", "an observation tower with a viewing platform"), ("silo", "Silo", "Silos|Grain elevators", "grain storage silos"),
         ("baca", "Fabrika bacası", "Chimneys|Factory chimneys", "a tall factory chimney"), ("pagoda", "Pagoda", "Pagodas", "a pagoda"), ("su_carki", "Su çarkı", "Water wheels", "a water wheel")],
        ["a view from a tower", "a landscape", "a fireplace", "an ordinary house"], 2, ["Su değirmeni ile su çarkı aynı karede birlikte görünebilir."]),
    "commons_bisiklet_motosiklet": _t(
        "Bisiklet, Scooter ve Üç Tekerlekli Türleri Fotoğrafları",
        "Yarış, dağ, katlanır, yük, tandem ve yatık bisiklet; motorlu scooter, moped, üç tekerlekli, tek tekerlekli, yüksek tekerlekli eski bisiklet, itmeli scooter ve sepetli motosiklet fotoğrafları.",
        "Mikro ulaşım ve park yeri çalışmalarında taşıt türünü fotoğraftan ayırmak için.", "Gövde biçimiyle ayrılan iki ve üç tekerlekli taşıtlar seçildi.",
        "tr-iki-teker-commons-yolo11s-cls", "a photo of {}",
        [("yaris_bisikleti", "Yarış bisikleti", "Racing bicycles", "a road racing bicycle"), ("dag_bisikleti", "Dağ bisikleti", "Mountain bikes", "a mountain bike"), ("katlanir", "Katlanır bisiklet", "Folding bicycles", "a folding bicycle with small wheels"), ("yuk_bisikleti", "Yük bisikleti", "Freight bicycles", "a cargo bicycle"),
         ("tandem", "Tandem bisiklet", "Tandem bicycles", "a tandem bicycle"), ("yatik", "Yatık bisiklet", "Recumbent bicycles", "a recumbent bicycle"), ("motorlu_scooter", "Motorlu scooter", "Motor scooters", "a motor scooter like a Vespa"), ("moped", "Moped", "Mopeds", "a moped with pedals"),
         ("uc_tekerlekli", "Üç tekerlekli bisiklet", "Tricycles", "a tricycle"), ("tek_tekerlekli", "Tek tekerlekli bisiklet", "Unicycles", "a unicycle"), ("yuksek_tekerlekli", "Yüksek tekerlekli eski bisiklet", "Penny-farthings", "a penny-farthing high-wheel bicycle"),
         ("itmeli_scooter", "İtmeli scooter", "Kick scooters", "a kick scooter"), ("sepetli_motosiklet", "Sepetli motosiklet", "Sidecars", "a motorcycle with a sidecar")],
        ["a car", "a crowd in a street", "a bicycle wheel close-up", "a road"], 3, ["Yük bisikletlerinin bir bölümü üç tekerleklidir; iki sınıf yakın görünür."], yasak=r"military|army|wars?\b|races?\b|championships?"),
    "commons_ev_aletleri": _t(
        "Ev Aletleri Fotoğrafları",
        "Çamaşır makinesi, buzdolabı, mikrodalga fırın, elektrikli süpürge, ekmek kızartma makinesi, dikiş makinesi, daktilo, su ısıtıcısı ve çaydanlık, mutfak robotu, vantilatör, avize, radyatör ve kahve değirmeni fotoğrafları.",
        "Geri dönüşüm, ikinci el ve eşya envanteri fotoğraflarını türe göre ayırmak için.", "Evlerde sık bulunan, görünümüyle ayrılan aletler seçildi; eski ve yeni örnekler birlikte bulunur.",
        "tr-ev-aleti-commons-yolo11s-cls", "a photo of {}",
        [("camasir_makinesi", "Çamaşır makinesi", "Washing machines", "a washing machine"), ("buzdolabi", "Buzdolabı", "Refrigerators", "a refrigerator"), ("mikrodalga", "Mikrodalga fırın", "Microwave ovens", "a microwave oven"), ("supurge", "Elektrikli süpürge", "Vacuum cleaners", "a vacuum cleaner"),
         ("ekmek_kizartma", "Ekmek kızartma makinesi", "Toasters", "a toaster"), ("dikis_makinesi", "Dikiş makinesi", "Sewing machines", "a sewing machine"), ("daktilo", "Daktilo", "Typewriters", "a typewriter"), ("caydanlik", "Su ısıtıcısı ve çaydanlık", "Kettles", "a kettle"),
         ("blender", "Blender", "Blenders", "a kitchen blender"), ("vantilator", "Vantilatör", "Electric fans", "an electric fan"), ("avize", "Avize", "Chandeliers", "a chandelier"), ("radyator", "Radyatör", "Radiators", "a heating radiator"), ("kahve_degirmeni", "Kahve değirmeni", "Coffee grinders", "a coffee grinder")],
        ["a building", "a shop front", "an electronic circuit board", "an empty room"], 1, ["Müzelerdeki eski örnekler günümüz ürünlerinden farklı görünür."], eski=True),
    "commons_elektronik_cihazlar": _t(
        "Elektronik Cihaz Fotoğrafları",
        "Sayısal fotoğraf makinesi, radyo, televizyon, çevirmeli telefon, dizüstü bilgisayar, akıllı telefon, hesap makinesi, kulaklık, hoparlör, bilgisayar faresi, klavye ve kol saati fotoğrafları.",
        "Elektronik atık ayırma, ikinci el ilanı ve teknoloji arşivi fotoğraflarını türe göre etiketlemek için.", "Günlük hayatta sık görülen elektronik eşyalar seçildi; marka etiketi yoktur.",
        "tr-elektronik-cihaz-commons-yolo11s-cls", "a photo of {}",
        [("fotograf_makinesi", "Sayısal fotoğraf makinesi", "Digital cameras", "a digital camera"), ("radyo", "Radyo", "Radio receivers", "a radio receiver"), ("televizyon", "Televizyon", "Television sets", "a television set"), ("cevirmeli_telefon", "Çevirmeli telefon", "Rotary dial telephones", "a rotary dial telephone"),
         ("dizustu", "Dizüstü bilgisayar", "Laptops", "a laptop computer"), ("akilli_telefon", "Akıllı telefon", "Smartphones", "a smartphone"), ("hesap_makinesi", "Hesap makinesi", "Calculators", "a pocket calculator"), ("kulaklik", "Kulaklık", "Headphones", "headphones"),
         ("hoparlor", "Hoparlör", "Loudspeakers", "a loudspeaker"), ("fare", "Bilgisayar faresi", "Computer mice", "a computer mouse"), ("klavye", "Bilgisayar klavyesi", "Computer keyboards", "a computer keyboard"), ("kol_saati", "Kol saati", "Wristwatches", "a wristwatch")],
        ["a circuit board", "a cardboard box", "a screenshot of software", "a photograph taken with a camera, showing a landscape"], 1, ["Klavye ile dizüstü bilgisayar yakın çekimde karışabilir."], yasak=r"screenshots?|software|taken with|photographs by|circuit boards?|packaging|teardown", eski=True),
    "commons_su_yapilari": _t(
        "Su Yapıları Fotoğrafları",
        "Kemer baraj, ağırlık barajı, dolgu baraj, kanal havuzu, bağlama (savak), dalgakıran, balık geçidi, dolusavak ve kuru havuz fotoğrafları ve yapı türü etiketi.",
        "Baraj, kanal ve kıyı yapısı envanterinde saha fotoğraflarını türe göre ayırmak için.", "Su mühendisliğinde sık geçen, dışarıdan ayırt edilebilen yapılar seçildi.",
        "tr-su-yapisi-commons-yolo11s-cls", "a photo of {}",
        [("kemer_baraj", "Kemer baraj", "Arch dams", "a curved concrete arch dam"), ("agirlik_baraji", "Beton ağırlık barajı", "Gravity dams", "a straight concrete gravity dam"), ("dolgu_baraj", "Dolgu baraj", "Embankment dams", "an earth or rock embankment dam"), ("kanal_havuzu", "Kanal havuzu", "Canal locks", "a canal lock with gates"),
         ("baglama", "Bağlama (savak)", "Weirs", "a river weir"), ("dalgakiran", "Dalgakıran", "Breakwaters", "a harbour breakwater"), ("balik_gecidi", "Balık geçidi", "Fish ladders", "a fish ladder"), ("dolusavak", "Dolusavak", "Spillways", "a dam spillway"), ("kuru_havuz", "Kuru havuz", "Dry docks", "a ship in a dry dock")],
        ["a natural waterfall", "a lake without structures", "a boat at sea", "a bridge"], 4, ["Ağırlık barajı, dolgu baraj ve dolusavak aynı karede birlikte görünebilir."]),
}
