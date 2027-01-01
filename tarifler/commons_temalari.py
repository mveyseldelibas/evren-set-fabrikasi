"""Wikimedia Commons fotoğraf temaları (commons_foto motoru). 31.12.2026.

Sahip: "uydu ve doğa dışında apayrı konular". Hepsi nesne/yapı/araç/alet fotoğrafı; askerî silah, sağlık/tıp ve kişi/kimlik
temaları yoktur. Kategori kökleri temalar ve sınıflar arasında ayrıktır (test: test_sinif_adi_ve_kategori_tekrari_yok); ağaçların
kesiştiği yerlerde `yasak` düzenli ifadesi dosyanın kategorilerine bakıp öteki temanın kategorisini taşıyanı eler.
Sınıf adları dosya düzeni için ASCII, `tr` kartta düzgün Türkçe. Sıra = kuyruk önceliği.
"""
from tarifler import commons_foto
from tarifler.commons_temalari2 import IKINCI

ORTAK_SINIRLAR = [
    "Etiketler Wikimedia Commons kategori ağacından gelir (topluluk kategorilemesi); elle denetlenmedi.",
    "Listede olmayan bir nesne de en benzer sınıfa atanır; model 'bilmiyorum' demez.",
]


def S(ad, tr, kategoriler, **kw):
    return {"ad": ad, "tr": tr, "kategoriler": [k if k.startswith("Category:") else "Category:" + k for k in kategoriler], **kw}


# Türkiye'deki yapı türleri (dış görünüm). İkinci temanın (mimari öğeler) kategorilerini taşıyan dosyalar burada alınmaz.
YAPI_YASAK = (r"interiors?|inside|inscriptions?|calligraph|mihrab|minbar|minaret|muqarnas|portals?\b|dome|[sş]adırvan|shadirvan|"
              r"plaques?|information boards?|panels?|tombstones?|sarcophag|carpets?|textiles?|lamps?|bowls?|towels?|pe[sş]temal|mosaics?|frescoes?|"
              r"ceilings?|columns?|capitals?|pulpit|altar|crucifix|icons?|bazaars?|markets?|shops?|souvenirs?|cistern|sarn[ıi]ç|petroglyph|rock reliefs?")

TEMALAR = {
    "commons_tr_tarihi_yapilar": {
        "ele_sepya": True, "ele_beyaz_sayfa": True,
        "ad": "Türkiye'de Tarihî Yapı Türleri - Dış Görünüm (Wikimedia Commons)",
        "aciklama": "Türkiye'deki cami, kilise, kale, tarihî köprü, çeşme, hamam, türbe, kervansaray, medrese ve saat kulesi gibi yapı türlerinin "
                    "dış görünüm fotoğrafları ve yapı türü etiketi (Wikimedia Commons, Wiki Loves Monuments yüklemeleri dahil).",
        "neden": "Kültür varlığı envanterinde, haritadaki yapı noktalarının türünü fotoğraftan önermek ve yüklenen fotoğrafları türe göre "
                 "sıralamak için kullanılabilir; Türkiye'ye özgü yapı türleri (kervansaray, medrese, türbe) genel görüntü setlerinde yoktur.",
        "amac": "Türkiye'de tarihî yapı envanterinde sık geçen on yapı türü seçildi; iç mekân ve ayrıntı kategorileri alınmadı.",
        "model_adi": "tr-tarihi-yapi-turu-commons-yolo11s-cls", "yasak": YAPI_YASAK, "derinlik": 4,
        "siniflar": [
            S("cami", "Cami", ["Mosques in Turkey"], anahtar=r"mosque|camii|\bcami\b|mescit|masjid", baslik_sart=True),
            S("kilise", "Kilise", ["Churches in Turkey"], anahtar=r"church|kilise|chapel|cathedral|basilica|monaster|manast[ıi]r", baslik_sart=True),
            S("kale", "Kale", ["Castles in Turkey"], anahtar=r"castle|fortress|\bkale\b|kalesi|fortif|\bfort\b|citadel", baslik_sart=True, alt_yasak=r"rock|relief|gavurkale"),
            S("tarihi_kopru", "Tarihî taş köprü", ["Ottoman bridges in Turkey", "Stone bridges in Turkey", "Arch bridges in Turkey"], anahtar=r"bridge|k[öo]pr[üu]|viaduct", baslik_sart=True, yasak=r"highway|motorway|expressway|suspension|cable|railway|footbridge|pedestrian|overpass|toll|dam\b|reservoir|lake|canyon"),
            S("cesme", "Çeşme", ["Fountains in Turkey"], anahtar=r"fountain|[çc]e[sş]me|sebil", baslik_sart=True, alt_yasak=r"[sş]adırvan|shadirvan|statue|nymphae|snow|spring|water"),
            S("hamam", "Hamam", ["Hammams in Turkey"], anahtar=r"hamam|hammam|bathhouse|\bbaths?\b", baslik_sart=True, yasak=r"museum|tellak|objects?|tools?|bathing"),
            S("turbe", "Türbe", ["Türbes in Turkey"], anahtar=r"t[üu]rbe|tomb|mausoleum|k[üu]mbet", baslik_sart=True, yasak=r"cenotaph|graves?|grave"),
            S("kervansaray", "Kervansaray ve han", ["Caravanserais in Turkey"], anahtar=r"caravanserai|kervansaray|\bhan\b|han[ıi]\b|\bhan,", baslik_sart=True, yasak=r"jewel|goldsmith|gold market"),
            S("medrese", "Medrese", ["Madrasas in Turkey"], anahtar=r"madrasa|madrasah|medrese|medresesi", baslik_sart=True, yasak=r"exhibits?|signs?|boards?"),
            S("saat_kulesi", "Saat kulesi", ["Clock towers in Turkey"], anahtar=r"clock ?tower|saat kule|clock-tower", baslik_sart=True),
        ],
        "sinirlar": ["Sınıflar yapı türüdür, mimari dönem ya da il değil; aynı kompleksteki cami ve medrese aynı karede görünebilir.",
                     "Fotoğrafların çoğu Wiki Loves Monuments yüklemesidir: gündüz, dışarıdan, iyi havada çekilmiş kareler baskındır."],
    },
    "commons_islam_mimari_ogeleri": {
        "ele_sepya": True, "ele_beyaz_sayfa": True,
        "ad": "Türkiye'de İslam Mimarisi Öğeleri (Wikimedia Commons)",
        "aciklama": "Türkiye'deki camilerde ve külliyelerde minare, şadırvan, mihrap, minber, taç kapı ve kubbe fotoğrafları ve öğe etiketi.",
        "neden": "Yapı envanterinde ya da arşivde etiketsiz duran detay fotoğraflarını mimari öğeye göre ayırmak için; öğe düzeyindeki Türkçe "
                 "etiketli açık görüntü seti çok azdır.",
        "amac": "Osmanlı ve Selçuklu mimarisinde adı geçen belirgin yapı öğeleri seçildi.",
        "model_adi": "tr-islam-mimari-ogesi-commons-yolo11s-cls", "yasak": r"inscription|calligraph", "derinlik": 3,
        "siniflar": [
            S("minare", "Minare", ["Minarets in Turkey"]),
            S("sadirvan", "Şadırvan", ["Şadırvans in Turkey"]),
            S("mihrap", "Mihrap", ["Mihrabs in Turkey"]),
            S("minber", "Minber", ["Minbars in Turkey"]),
            S("tac_kapi", "Taç kapı ve portal", ["Portals in Turkey"]),
            S("kubbe", "Kubbe", ["Domes in Turkey"]),
        ],
        "sinirlar": ["Öğeler çoğu karede bir yapının parçasıdır; minare ile taç kapı aynı karede birlikte görünebilir."],
    },
    "commons_mineraller": {
        "ad": "Mineral Örnekleri Fotoğrafları (Wikimedia Commons)",
        "aciklama": "Kuvars, kalsit, pirit, florit, malahit, hematit, galen, jips, barit ve sfalerit örneklerinin fotoğrafları ve mineral adı etiketi.",
        "neden": "Müze, okul ve amatör koleksiyonlardaki etiketsiz mineral fotoğraflarını ilk elemeden geçirmek için bir başlangıç; mineral adı "
                 "etiketli açık fotoğraf seti Türkçe adlarla yoktur.",
        "amac": "Commons'ta bol fotoğrafı olan ve görsel olarak ayırt edilebilen yaygın mineraller seçildi.",
        "model_adi": "tr-mineral-ornek-commons-yolo11s-cls",
        "yasak": r"thin sections?|microscop|crystal structures?|mines?\b|mining|quarr|jewel|ring|necklace|pendant|beads?|carvings?|sculptures?|statues?|polariz|spectr",
        "derinlik": 3,
        "siniflar": [
            S("kuvars", "Kuvars", ["Quartz"], alt_yasak=r"mineral deposit|mines?|crystal structure"),
            S("kalsit", "Kalsit", ["Calcite"]),
            S("pirit", "Pirit", ["Pyrite"]),
            S("florit", "Florit", ["Fluorite"]),
            S("malahit", "Malahit", ["Malachite"]),
            S("hematit", "Hematit", ["Hematite"]),
            S("galen", "Galen", ["Galena"]),
            S("jips", "Jips", ["Gypsum"]),
            S("barit", "Barit", ["Baryte"]),
            S("sfalerit", "Sfalerit", ["Sphalerite"]),
        ],
        "sinirlar": ["Örnekler çoğunlukla müze ve koleksiyon fotoğrafıdır (siyah ya da beyaz fon); sahada, kayaç içinde görülen mineralde başarı düşer.",
                     "Aynı mineralin farklı renk ve kristal biçimleri aynı sınıftadır; kuvars sınıfı ametist gibi çeşitleri de içerir."],
    },
    "commons_kayaclar": {
        "ad": "Kayaç Örnekleri Fotoğrafları (Wikimedia Commons)",
        "aciklama": "Granit, bazalt, mermer, kireçtaşı, kumtaşı, obsidyen, gnays, şist, tüf ve travertenin fotoğrafları ve kayaç adı etiketi.",
        "neden": "Jeoloji dersi, saha notları ve taş ocağı/yapı taşı fotoğraflarının ilk sınıflandırması için; kayaç adı etiketli açık fotoğraf seti yok denecek kadar azdır.",
        "amac": "Türkiye'de yapı taşı ve jeolojik harita biriminde sık geçen kayaç türleri seçildi.",
        "model_adi": "tr-kayac-ornek-commons-yolo11s-cls",
        "yasak": r"quarr|buildings?|churches|church|castles?|walls?|sculptures?|statues?|monuments?|bridges?|cathedrals?|temples?|houses?|"
                 r"countertops?|tiles?|flooring|thin sections?|microscop|mines?\b|mining|geological maps?|stratigraph",
        "derinlik": 3,
        "siniflar": [
            S("granit", "Granit", ["Granite"]),
            S("bazalt", "Bazalt", ["Basalt"]),
            S("mermer", "Mermer", ["Marble"]),
            S("kirectasi", "Kireçtaşı", ["Limestone"]),
            S("kumtasi", "Kumtaşı", ["Sandstone"]),
            S("obsidyen", "Obsidyen", ["Obsidian"]),
            S("gnays", "Gnays", ["Gneiss"]),
            S("sist", "Şist", ["Schist"]),
            S("tuf", "Tüf", ["Tuff"]),
            S("traverten", "Traverten", ["Travertine"]),
        ],
        "sinirlar": ["Kayaç adı fotoğrafın ölçeğini söylemez: el örneği, mostra ve dağ yamacı aynı sınıfta olabilir.",
                     "Granit, gnays ve şist gibi benzer dokulu kayaçlar birbirine karışır."],
    },
    "commons_muzik_aletleri": {
        "ad": "Müzik Aletleri Fotoğrafları (Wikimedia Commons)",
        "aciklama": "Gitar, keman, flüt, klarnet, trompet, akordeon, piyano, saksafon ve arp fotoğrafları ve alet etiketi.",
        "neden": "Müzik arşivi, çalgı satış ilanı ve müze fotoğraflarını alet türüne göre ayırmak için; Türkçe etiketli açık alet fotoğraf seti yoktur.",
        "amac": "Commons'ta bol fotoğrafı olan, birbirinden görsel olarak ayrılan çalgılar seçildi. Türk çalgıları (bağlama, ney, tanbur, zurna) Commons'ta sınıf başına yeterli fotoğrafa ulaşmadığı için dahil edilmedi.",
        "model_adi": "tr-muzik-aleti-commons-yolo11s-cls",
        "yasak": r"musicians?|concerts?|players?|playing|orchestras?|bands?|performances?|festivals?|workshops?|makers?|luthier|sheet music|"
                 r"scores?|tablature|patents?|manufactur|factory|shops?|stores?|exhibitions?|museums?|schools?|lessons?|singers?|dancers?|"
                 r"cases?|parts of|details of|bridges? \(|pickups?|strings of",
        "derinlik": 3,
        "siniflar": [
            S("gitar", "Gitar", ["Guitars"]),
            S("keman", "Keman", ["Violins"]),
            S("flut", "Flüt", ["Flutes"]),
            S("klarnet", "Klarnet", ["Clarinets"]),
            S("trompet", "Trompet", ["Trumpets"]),
            S("akordeon", "Akordeon", ["Accordions"]),
            S("piyano", "Piyano", ["Pianos"]),
            S("saksafon", "Saksafon", ["Saxophones"]),
            S("arp", "Arp", ["Harps"]),
        ],
        "sinirlar": ["Fotoğrafların bir kısmı çalan kişiyle birlikte olabilir; yüzü ön planda olanlar kaba bir yüz süzgeciyle atıldı.",
                     "Gitar sınıfı akustik, elektro ve bas gitarı birlikte içerir."],
    },
    "commons_gemi_turleri": {
        "ele_sepya": True, "ele_beyaz_sayfa": True,
        "ad": "Sivil Gemi ve Tekne Türleri (Wikimedia Commons)",
        "aciklama": "Konteyner gemisi, petrol tankeri, feribot, kruvazör, römorkör, yelkenli yat, motor yat, balıkçı teknesi, katamaran, LNG tankeri, "
                    "buzkıran ve kanatlı vapur fotoğrafları ve tür etiketi.",
        "neden": "Liman, kıyı gözlemi ve deniz trafiği arşivlerinde gemi fotoğraflarını tür etiketiyle düzenlemek için; sivil gemi türü etiketli açık fotoğraf seti azdır.",
        "amac": "Ticaret ve yolcu taşımacılığında sık görülen, siluetiyle ayrılabilen gemi türleri seçildi; savaş gemisi ve denizaltı alınmadı.",
        "model_adi": "tr-gemi-turu-commons-yolo11s-cls",
        "yasak": r"navy|naval|warships?|submarines?|aircraft carriers?|destroyers?|frigates?|battleships?|cruisers? \(|wrecks?|shipwrecks?|sinking|models? of|"
                 r"drawings?|ship plans?|bows? of|funnels?|bridges? of ships|cargo|containers? stacks?|launch|christening|crews?|lifeboats?|tenders?|davits?|interiors?|cabins?|decks?|"
                 r"passengers?|menus?|brochures?|advertis\w*|paintings?|ship models?|conferences?|parties|party|documents?|letters?|diagrams?|renders?|3d|history of|"
                 r"historical|historic|cockpit|helm|saloon|lounge|bar\b|restaurant",
        "derinlik": 3,
        "siniflar": [
            S("konteyner_gemisi", "Konteyner gemisi", ["Container ships"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)"),
            S("petrol_tankeri", "Petrol tankeri", ["Oil tankers"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)", alt_yasak=r"document|letter|diagram|damage|spill|terminal|pipeline|refiner|world war|wwi|steamship"),
            S("feribot", "Feribot", ["Ferries"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)", alt_yasak=r"houseboat|compass|terminal|pier|dock|passenger|boarding|steam|paddle|history|historic"),
            S("kruvazor", "Yolcu (kruvaziyer) gemisi", ["Cruise ships"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)", alt_yasak=r"sail|tall ship|clipper|barque|yacht|schooner|windjammer|expedition|river|menu|brochure|postcard|poster|advertis|history|historic|wreck|accident|fire"),
            S("romorkor", "Römorkör", ["Tugboats"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)"),
            S("yelkenli_yat", "Yelkenli yat", ["Sailing yachts"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)"),
            S("motor_yat", "Motor yat", ["Motor yachts"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)", yasak=r"saloon|salon|lounge|cabin|helm|cockpit|detail|bow of|stern of|sundeck|sun deck|flybridge|party|launch event"),
            S("balikci_teknesi", "Balıkçı teknesi", ["Fishing vessels"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)"),
            S("katamaran", "Katamaran", ["Catamarans"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)"),
            S("lng_gemisi", "LNG tankeri", ["LNG carriers"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)"),
            S("buzkiran", "Buzkıran", ["Icebreakers"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)"),
            S("kanatli_vapur", "Kanatlı (yandan çarklı) vapur", ["Paddle steamers"], anahtar=r"\((ship|vessel|boat|tug|tugboat|ferry|yacht|catamaran|icebreaker|steamer|paddle)[^)]*\)|\(\d{4}\)"),
        ],
        "sinirlar": ["Aynı gemi tipi çok farklı boyutta olabilir; römorkör, balıkçı teknesi ve küçük feribot yakın görünür.",
                     "Fotoğrafların çoğu limanda ya da denizde yandan çekilmiştir."],
    },
    "commons_ucak_helikopter": {
        "ele_sepya": True, "ele_beyaz_sayfa": True,
        "ad": "Sivil Uçak ve Helikopter Türleri (Wikimedia Commons)",
        "aciklama": "Airbus A320, A330, A380, Boeing 737, 747, 777, 787, ATR 72, Embraer 190, Cessna 172, Robinson R44 ve Bell 206 fotoğrafları ve model etiketi.",
        "neden": "Havaalanı gözlemi ve uçak fotoğrafı arşivlerinde modeli etiketlemek için; model düzeyinde Türkçe etiketli açık fotoğraf seti yoktur.",
        "amac": "Türkiye'de sık görülen sivil yolcu uçakları ve hafif hava araçları seçildi; askerî uçak alınmadı.",
        "model_adi": "tr-ucak-modeli-commons-yolo11s-cls",
        "yasak": r"military|air forces?|airforce|navy|fighters?|bombers?|cockpits?|cabins?|seats?|crash|accidents?|incidents?|wrecks?|models? of|"
                 r"drawings?|diagrams?|engines? of|landing gears?|cargo holds?|assembly|production|factory|liveries? of|interiors?",
        "derinlik": 3,
        "siniflar": [
            S("airbus_a320", "Airbus A320", ["Airbus A320"], alt_yasak=r"a321|a319|a318|neo|interior"),
            S("airbus_a330", "Airbus A330", ["Airbus A330"]),
            S("airbus_a380", "Airbus A380", ["Airbus A380"]),
            S("boeing_737", "Boeing 737", ["Boeing 737"]),
            S("boeing_747", "Boeing 747", ["Boeing 747"]),
            S("boeing_777", "Boeing 777", ["Boeing 777"]),
            S("boeing_787", "Boeing 787", ["Boeing 787"]),
            S("atr_72", "ATR 72", ["ATR 72"]),
            S("embraer_190", "Embraer 190", ["Embraer 190"]),
            S("cessna_172", "Cessna 172", ["Cessna 172"]),
            S("robinson_r44", "Robinson R44 helikopteri", ["Robinson R44"]),
            S("bell_206", "Bell 206 helikopteri", ["Bell 206"]),
        ],
        "sinirlar": ["Aynı ailenin alt modelleri (A320/A321, 737-700/800) aynı sınıftadır ya da birbirine karışır; model ayrımı çoğu zaman kuyruk ve motor ayrıntısına bakar.",
                     "Fotoğrafların çoğu havaalanında dışarıdan, uçak spotter'ı tarafından çekilmiştir."],
    },
    "commons_is_makineleri": {
        "ele_sepya": True, "ele_beyaz_sayfa": True,
        "ad": "İş Makineleri Fotoğrafları (Wikimedia Commons)",
        "aciklama": "Ekskavatör, dozer, forklift, kule vinç, mobil vinç, yol silindiri, beton mikseri, kazıcı-yükleyici, damperli kamyon, beton pompası, "
                    "kazık çakma makinesi ve sepetli platform fotoğrafları ve makine etiketi.",
        "neden": "Şantiye, ihale ve ekipman kiralama arşivlerinde makine türünü fotoğraftan çıkarmak, saha görüntülerinde envanter yapmak için; "
                 "Türkçe etiketli açık iş makinesi fotoğraf seti yoktur.",
        "amac": "Şantiyede sık görülen, görünümüyle ayrılan iş makineleri seçildi.",
        "model_adi": "tr-is-makinesi-commons-yolo11s-cls",
        "yasak": r"models? of|drawings?|diagrams?|parts of|cabs? of|buckets? of|tracks? of|toys?|scale|museums?|accidents?|collapse|operators?|workers?",
        "derinlik": 3,
        "siniflar": [
            S("ekskavator", "Ekskavatör", ["Excavators"], alt_yasak=r"compact|mini|bucket-wheel|bagger"),
            S("dozer", "Dozer", ["Bulldozers"]),
            S("forklift", "Forklift", ["Forklifts"]),
            S("kule_vinc", "Kule vinç", ["Tower cranes"]),
            S("mobil_vinc", "Mobil vinç", ["Mobile cranes"]),
            S("yol_silindiri", "Yol silindiri", ["Road rollers"]),
            S("beton_mikseri", "Beton mikseri", ["Concrete mixers"]),
            S("kazici_yukleyici", "Kazıcı-yükleyici", ["Backhoe loaders"]),
            S("damperli_kamyon", "Damperli kamyon", ["Dump trucks"]),
            S("beton_pompasi", "Beton pompası", ["Concrete pumps"]),
            S("kazik_cakma", "Kazık çakma makinesi", ["Pile drivers"]),
            S("sepetli_platform", "Sepetli platform", ["Aerial work platforms"]),
        ],
        "sinirlar": ["Aynı makinenin farklı marka ve boyutları aynı sınıftadır; ekskavatör ile kazıcı-yükleyici ve dozer yakın görünür.",
                     "Fotoğrafların çoğu açık havada, makine çalışırken ya da park halinde yandan çekilmiştir."],
    },
    "commons_tarim_makineleri": {
        "ele_sepya": True, "ele_beyaz_sayfa": True,
        "ad": "Tarım Makineleri Fotoğrafları (Wikimedia Commons)",
        "aciklama": "Traktör, biçerdöver, pulluk, silindirik balya makinesi, mibzer, patates hasat makinesi, gübre dağıtıcı, kültivatör ve yağmurlama sulama fotoğrafları ve makine etiketi.",
        "neden": "Tarım ekipmanı arşivi, ikinci el ilan ve kooperatif envanteri fotoğraflarını makine türüne göre ayırmak için; Türkçe etiketli açık tarım makinesi fotoğraf seti yoktur.",
        "amac": "Türkiye tarımında yaygın makineler seçildi; görsel olarak ayrılan uç ve gövde biçimleri öncelikli.",
        "model_adi": "tr-tarim-makinesi-commons-yolo11s-cls",
        "yasak": r"models? of|drawings?|diagrams?|parts of|toys?|scale|museums?|exhibitions?|fairs?|shows?|competitions?|farmers?|workers?|ploughing matches?|"
                 r"in art|history of|steam",
        "derinlik": 3,
        "siniflar": [
            S("traktor", "Traktör", ["Tractors"]),
            S("bicerdover", "Biçerdöver", ["Combine harvesters"]),
            S("pulluk", "Pulluk", ["Ploughs"]),
            S("balya_makinesi", "Silindirik balya makinesi", ["Round balers"]),
            S("mibzer", "Mibzer (ekim makinesi)", ["Seed drills"]),
            S("patates_hasat", "Patates hasat makinesi", ["Potato harvesters"]),
            S("gubre_dagitici", "Gübre dağıtıcı", ["Manure spreaders"]),
            S("kultivator", "Kültivatör", ["Cultivators"]),
            S("yagmurlama_sulama", "Yağmurlama sulama", ["Irrigation sprinklers", "Center pivot irrigation"]),
        ],
        "sinirlar": ["Tarım makinelerinde römork ve bağlı alet traktörle aynı karede olabilir; traktör sınıfı bunu da içerir.",
                     "Fotoğrafların çoğu Avrupa ve Kuzey Amerika'dandır; Türkiye'deki yerli modeller az temsil edilir."],
    },
    "commons_el_aletleri": {
        "ele_sepya": True,
        "ad": "El Aletleri Fotoğrafları (Wikimedia Commons)",
        "aciklama": "Çekiç, tornavida, pense, anahtar, testere, rende, keski, balta, mengene ve kürek fotoğrafları ve alet etiketi.",
        "neden": "Hırdavat, ikinci el ilan ve atölye envanteri fotoğraflarını alet türüne göre ayırmak için; Türkçe etiketli açık el aleti fotoğraf seti yoktur.",
        "amac": "Atölyede ve evde en sık geçen on el aleti seçildi.",
        "model_adi": "tr-el-aleti-commons-yolo11s-cls",
        "yasak": r"drawings?|diagrams?|patents?|symbols?|icons?|coats? of arms|heraldry|logos?|stamps?|prehistoric|stone age|archaeolog|medieval|ancient|"
                 r"weapons?|battle|war|viking|ceremonial|museums?|tools? in art|workshops?|carpenters?|workers?|users?",
        "derinlik": 3,
        "siniflar": [
            S("cekic", "Çekiç", ["Hammers"], alt_yasak=r"sledge|gavel|geological|hammers? (in|of) (art|heraldry)|piano|war"),
            S("tornavida", "Tornavida", ["Screwdrivers"]),
            S("pense", "Pense", ["Pliers"]),
            S("anahtar", "Somun anahtarı", ["Wrenches"]),
            S("testere", "Testere", ["Saws"], alt_yasak=r"sawmill|chain ?saws?|band ?saws?|circular|power|buzz"),
            S("rende", "Rende", ["Planes (tools)"]),
            S("keski", "Keski", ["Chisels"]),
            S("balta", "Balta", ["Axes"], alt_yasak=r"battle|war|viking|throwing|ceremonial|stone|bronze|flint|prehistoric"),
            S("mengene", "Mengene", ["Vises"]),
            S("kurek", "Kürek", ["Shovels"]),
        ],
        "sinirlar": ["Ürün fotoğrafı tarzı kareler (beyaz fon) çoktur; atölyede kullanım halindeki alet karelerinde başarı düşer.",
                     "Pense, anahtar ve kerpeten gibi yakın aletler karışabilir."],
    },
    "commons_mimari_uslup": {
        "ele_sepya": True, "ele_beyaz_sayfa": True,
        "ad": "Mimari Üslup Fotoğrafları - Dış Cephe (Wikimedia Commons)",
        "aciklama": "Gotik, Barok, Romanesk, Rönesans, Neoklasik, Art Nouveau, Art Deco, Brütalist, Modernist, Postmodern ve Gotik canlanma üslubundaki "
                    "yapıların dış cephe fotoğrafları ve üslup etiketi.",
        "neden": "Mimarlık arşivi, tarihî çevre envanteri ve turistik fotoğraf koleksiyonlarında üslup etiketini önermek için kullanılabilir; "
                 "üslup düzeyinde Türkçe etiketli açık fotoğraf seti yoktur.",
        "amac": "Dünya mimarlığında ders kitabı düzeyinde ayrılan on bir üslup seçildi; Türkiye'ye özgü yapı kategorileri (ilk iki tema) bu temadan ayrıdır.",
        "model_adi": "tr-mimari-uslup-commons-yolo11s-cls",
        "yasak": r"interior|inscription|calligraph|turkey|türkiye|istanbul|ankara|izmir|mosques?|minaret|detail|windows?|doors?|portals?|stained glass|"
                 r"sculptures?|statues?|organs?|altars?|vaults?|ceilings?|staircases?",
        "derinlik": 3, "cagri_butcesi": 200,
        "siniflar": [
            S("gotik", "Gotik", ["Gothic architecture"]),
            S("barok", "Barok", ["Baroque architecture"]),
            S("romanesk", "Romanesk", ["Romanesque architecture"]),
            S("ronesans", "Rönesans", ["Renaissance architecture"]),
            S("neoklasik", "Neoklasik", ["Neoclassical architecture"]),
            S("art_nouveau", "Art Nouveau", ["Art Nouveau architecture"]),
            S("art_deco", "Art Deco", ["Art Deco architecture"]),
            S("brutalist", "Brütalist", ["Brutalist architecture"]),
            S("modernist", "Modernist", ["Modernist architecture"]),
            S("postmodern", "Postmodern", ["Postmodern architecture"]),
            S("gotik_canlanma", "Gotik canlanma (Neo-Gotik)", ["Gothic Revival architecture"]),
        ],
        "sinirlar": ["Üslup sınırları keskin değildir; bir yapı birden çok üslubu taşıyabilir ve kategori bunu tek üsluba indirger.",
                     "Fotoğrafların çoğu Avrupa ve Kuzey Amerika yapılarıdır."],
    },
}

TEMALAR.update({k: v["tema"] for k, v in IKINCI.items()})      # 01.01.2027: ikinci takım

# Kuyruğa (SIRA) yalnız yerel pilotta görüntüleri elle denetlenen ve yanlış oranı kabul edilebilir bulunan temalar girer.
# Ötekiler (tarif dosyaları hazır; pilot bekliyor ya da pilotta yanlış oranı yüksek çıktı) kuyruk dışında bekler;
# kuyruğa almak için kimliği buraya eklemek yeter.
SIRADA = ["commons_ucak_helikopter", "commons_gemi_turleri", "commons_tarim_makineleri", "commons_is_makineleri",
          "commons_elektronik_cihazlar", "commons_ozel_gorev_tasitlari", "commons_bisiklet_motosiklet", "commons_ev_aletleri"]   # 31.12 ve 01.01 tam ölçekli bulut denemelerinde örnek sayfaları temiz çıktı


def tarif(tid: str) -> dict:
    t = TEMALAR[tid]
    return commons_foto.tarif_olustur(
        id=tid, ad=t["ad"], aciklama=t["aciklama"], neden=t["neden"], amac=t["amac"], siniflar=t["siniflar"], model_adi=t["model_adi"],
        sinirlar=ORTAK_SINIRLAR + t["sinirlar"], yasak=t.get("yasak"), ele_sepya=t.get("ele_sepya", False), ele_beyaz_sayfa=t.get("ele_beyaz_sayfa", False), derinlik=t.get("derinlik", 3), cagri_butcesi=t.get("cagri_butcesi", 200))
