"""Hindi wording for the insights, the recommendations and the report.

The English sentence is the key. Each sentence is a template: the numbers are
calculated in insight_service and placed into the `{...}` slots, so both
languages always show the same figures. A sentence without a Hindi entry is
returned in English.
"""

LANGUAGES = ("en", "hi")

HI_MONTHS = {
    "Jan": "जनवरी", "Feb": "फ़रवरी", "Mar": "मार्च", "Apr": "अप्रैल", "May": "मई", "Jun": "जून",
    "Jul": "जुलाई", "Aug": "अगस्त", "Sep": "सितंबर", "Oct": "अक्टूबर", "Nov": "नवंबर", "Dec": "दिसंबर",
}

# Words that name a column of the data ("State", "Size") or a fixed value from the cleaning step.
HI_WORDS = {
    "State": "राज्य", "Country": "देश", "Province": "प्रांत", "Territory": "क्षेत्र", "Region": "क्षेत्र",
    "City": "शहर", "Size": "साइज़", "Colour": "रंग", "Color": "रंग", "Variant": "वैरिएंट",
    "Channel": "चैनल", "Fulfilment": "डिलीवरी का तरीका", "Fulfilment channel": "डिलीवरी चैनल",
    "Sales channel": "बिक्री चैनल", "Product": "उत्पाद", "Category": "श्रेणी",
    "Unknown": "अज्ञात", "Uncategorised": "बिना श्रेणी", "Not provided": "उपलब्ध नहीं",
    "All": "सभी", "High": "उच्च", "Medium": "मध्यम", "Low": "कम",
    "Revenue": "राजस्व", "Products": "उत्पाद", "Geography": "भूगोल",
    "Orders and fulfilment": "ऑर्डर और डिलीवरी", "Time": "समय",
}

# The form used before a postposition ("इन राज्यों में", "राज्यों से"). A label without an entry keeps its basic form.
HI_OBLIQUE_PLURALS = {
    "State": "राज्यों", "Country": "देशों", "Province": "प्रांतों", "Territory": "क्षेत्रों", "Region": "क्षेत्रों",
    "City": "शहरों",
}

HI = {
    # ------------------------------------------------------------ insights: revenue
    "Net revenue": "शुद्ध राजस्व",
    "Gross sales of {gross} minus {returns} of returns, from {orders} orders.":
        "{gross} की सकल बिक्री में से {returns} की वापसी घटाकर, {orders} ऑर्डर से।",
    "From {orders} orders. The selection contains no returns.":
        "{orders} ऑर्डर से। इस चयन में कोई वापसी नहीं है।",
    "Average order value": "औसत ऑर्डर मूल्य",
    "The median order is {median}.": "माध्यिका (बीच का) ऑर्डर {median} का है।",
    "The median order is {median} and the average order contains {units} units.":
        "माध्यिका (बीच का) ऑर्डर {median} का है और एक औसत ऑर्डर में {units} इकाइयाँ होती हैं।",
    "The median order is {median} and the average order contains {units} units, so most orders are a single item.":
        "माध्यिका (बीच का) ऑर्डर {median} का है और एक औसत ऑर्डर में {units} इकाइयाँ होती हैं, "
        "यानी ज़्यादातर ऑर्डर में एक ही चीज़ होती है।",
    "Strongest month per trading day": "प्रति कारोबारी दिन सबसे मज़बूत महीना",
    "{best} of net revenue per day, compared with {worst} in {month}. Per-day figures are used because "
    "the months have different numbers of days.":
        "प्रति दिन {best} का शुद्ध राजस्व, जबकि {month} में यह {worst} था। प्रति दिन के आँकड़े इसलिए लिए गए हैं "
        "क्योंकि हर महीने में दिनों की संख्या अलग होती है।",
    # ------------------------------------------------------------ insights: products
    "Best-selling product": "सबसे ज़्यादा बिकने वाला उत्पाद",
    "{revenue} of net revenue ({share} of the total) from {units} units.":
        "{units} इकाइयों से {revenue} का शुद्ध राजस्व (कुल का {share})।",
    "Largest category": "सबसे बड़ी श्रेणी",
    "{share} of net revenue, at an average price of {price} per unit.":
        "शुद्ध राजस्व का {share}, प्रति इकाई औसत कीमत {price}।",
    "Revenue from the top 20% of products": "शीर्ष 20% उत्पादों से राजस्व",
    "{top} of {total} products. {count} products ({share} of the range) generate 80% of net revenue.":
        "{total} में से {top} उत्पाद। {count} उत्पाद (पूरी रेंज का {share}) शुद्ध राजस्व का 80% लाते हैं।",
    "Best-selling {variants}": "सबसे ज़्यादा बिकने वाले {variants}",
    "Together {share} of units sold.": "मिलाकर बिकी इकाइयों का {share}।",
    # ------------------------------------------------------------ insights: geography
    "Largest {region}": "सबसे बड़ा {region}",
    "{share} of net revenue. The top {count} {regions} ({names}) generate {top_share}.":
        "शुद्ध राजस्व का {share}। शीर्ष {count} {regions} ({names}) मिलकर {top_share} लाते हैं।",
    "Largest city": "सबसे बड़ा शहर",
    "{share} of net revenue from {orders} orders.": "{orders} ऑर्डर से शुद्ध राजस्व का {share}।",
    # ------------------------------------------------------------ insights: orders and fulfilment
    "Cancellation rate": "रद्दीकरण दर",
    "{cancelled} of {placed} order lines were cancelled before shipping.":
        "{placed} में से {cancelled} ऑर्डर लाइनें भेजे जाने से पहले रद्द हुईं।",
    "Largest {channel}": "सबसे बड़ा {channel}",
    "{share} of gross revenue.": "सकल राजस्व का {share}।",
    "{share} of gross revenue; {rate} of its order lines were cancelled.":
        "सकल राजस्व का {share}; इसकी {rate} ऑर्डर लाइनें रद्द हुईं।",
    "Return rate": "वापसी दर",
    "Return rate where returns are recorded": "वापसी दर, जहाँ वापसी दर्ज है",
    "{returned} of {billed} billed came back.": "बिल किए गए {billed} में से {returned} वापस आया।",
    "{returned} of {billed} billed came back. The data does not record returns for: {names}.":
        "बिल किए गए {billed} में से {returned} वापस आया। डेटा में इनकी वापसी दर्ज नहीं है: {names}।",
    "Weekend revenue per day": "सप्ताहांत में प्रति दिन राजस्व",
    "Compared with {weekday} on an average weekday.": "जबकि एक औसत कार्यदिवस पर यह {weekday} है।",
    # ------------------------------------------------------------ recommendations
    "{rate} of {placed} order lines were cancelled before shipping":
        "{placed} ऑर्डर लाइनों में से {rate} भेजे जाने से पहले रद्द हुईं",
    "{high}: {high_rate} of order lines cancelled; {low}: {low_rate}":
        "{high}: {high_rate} ऑर्डर लाइनें रद्द; {low}: {low_rate}",
    "Find out why orders are cancelled before shipping": "पता करें कि ऑर्डर भेजे जाने से पहले क्यों रद्द होते हैं",
    "Cancelled lines are demand that was won and then lost. The data does not record a reason, so "
    "the first step is to capture one (out of stock, buyer changed mind, delivery time).":
        "रद्द हुई लाइनें वह माँग है जो मिली और फिर हाथ से निकल गई। डेटा में कारण दर्ज नहीं है, इसलिए पहला "
        "कदम कारण दर्ज करना है (स्टॉक ख़त्म, ख़रीदार ने मन बदला, डिलीवरी का समय)।",
    "{rate} of {billed} billed was returned ({returned})": "बिल किए गए {billed} का {rate} वापस हुआ ({returned})",
    "Highest among large categories: {category} at {rate}": "बड़ी श्रेणियों में सबसे ज़्यादा: {category}, {rate}",
    "Reduce returns": "वापसी कम करें",
    "Each returned order costs shipping both ways and may not be resaleable. The data shows where "
    "returns are, not why, so the reasons have to be collected first.":
        "हर वापस आए ऑर्डर पर दोनों तरफ़ की शिपिंग का ख़र्च लगता है और हो सकता है कि वह दोबारा न बिके। डेटा यह "
        "दिखाता है कि वापसी कहाँ है, यह नहीं कि क्यों, इसलिए पहले कारण इकट्ठा करने होंगे।",
    "Add return data for {names} orders": "{names} ऑर्डर के लिए वापसी का डेटा जोड़ें",
    "The file never shows a return for these orders although returns are common elsewhere, so net "
    "revenue is overstated by whatever their returns are. A returns report for them would close the gap.":
        "फ़ाइल में इन ऑर्डर की कोई वापसी नहीं दिखती, जबकि बाकी जगह वापसी आम है। इसलिए शुद्ध राजस्व उतना ज़्यादा "
        "दिख रहा है जितनी इनकी वापसी है। इनकी वापसी रिपोर्ट मिलने से यह कमी पूरी हो जाएगी।",
    "{share} of gross revenue ({revenue}) has no return information":
        "सकल राजस्व के {share} ({revenue}) की वापसी की जानकारी नहीं है",
    "Investigate the fall in daily revenue": "रोज़ के राजस्व में गिरावट की जाँच करें",
    "Net revenue per trading day fell in every full month of the selection. A short period cannot "
    "separate a seasonal dip from a real decline, so compare with the same months of another year.":
        "इस चयन के हर पूरे महीने में प्रति कारोबारी दिन शुद्ध राजस्व गिरा है। छोटी अवधि से यह तय नहीं हो सकता कि "
        "यह मौसमी गिरावट है या असली, इसलिए किसी दूसरे साल के इन्हीं महीनों से तुलना करें।",
    "{month}: {revenue} per day": "{month}: प्रति दिन {revenue}",
    "Keep the best-selling products in stock": "सबसे ज़्यादा बिकने वाले उत्पाद स्टॉक में रखें",
    "A small part of the range carries most of the revenue, so a stock-out on one of these products "
    "costs far more than one on an average product.":
        "रेंज का छोटा हिस्सा ज़्यादातर राजस्व लाता है, इसलिए इनमें से किसी उत्पाद का स्टॉक ख़त्म होना किसी औसत "
        "उत्पाद के मुक़ाबले कहीं ज़्यादा महँगा पड़ता है।",
    "The top {count} products (20% of the range) generate {share} of net revenue":
        "शीर्ष {count} उत्पाद (रेंज का 20%) शुद्ध राजस्व का {share} लाते हैं",
    "Best seller: {product} with {revenue}": "सबसे ज़्यादा बिकने वाला: {product}, {revenue}",
    "Watch the dependence on the {category} category": "{category} श्रेणी पर निर्भरता पर नज़र रखें",
    "When one category is this large, a change in its demand or pricing moves the whole business.":
        "जब एक श्रेणी इतनी बड़ी हो, तो उसकी माँग या कीमत में बदलाव पूरे कारोबार को हिला देता है।",
    "{name}: {share} of net revenue": "{name}: शुद्ध राजस्व का {share}",
    "{name}: {share}": "{name}: {share}",
    "Weight stock towards the {variants} that sell": "स्टॉक उन्हीं {variants} का ज़्यादा रखें जो बिकते हैं",
    "Buying equal quantities of every {variant} leaves the popular ones short and the others unsold.":
        "हर {variant} बराबर मात्रा में ख़रीदने से ज़्यादा बिकने वाले कम पड़ जाते हैं और बाकी बिना बिके रह जाते हैं।",
    "{name}: {share} of units": "{name}: इकाइयों का {share}",
    "Prioritise the largest {regions} for delivery speed and advertising":
        "तेज़ डिलीवरी और विज्ञापन के लिए सबसे बड़े {regions} को प्राथमिकता दें",
    "Half of the revenue comes from a handful of {regions}, so improvements there reach most buyers.":
        "आधा राजस्व गिने-चुने {regions} से आता है, इसलिए वहाँ किए गए सुधार ज़्यादातर ख़रीदारों तक पहुँचते हैं।",
    "Review delivery to the {regions} with the most cancellations":
        "सबसे ज़्यादा रद्दीकरण वाले {regions} में डिलीवरी की समीक्षा करें",
    "These {regions} cancel at least {points} percentage points more often than the overall rate of {rate}.":
        "इन {regions} में रद्दीकरण कुल दर {rate} से कम से कम {points} प्रतिशत अंक ज़्यादा है।",
    "{name}: {rate} of order lines cancelled": "{name}: {rate} ऑर्डर लाइनें रद्द",
    "B2B is {share} of gross revenue from {orders} orders": "B2B, {orders} ऑर्डर से सकल राजस्व का {share} है",
    "Average order {business} vs {consumer} for consumers":
        "औसत ऑर्डर {business}, जबकि उपभोक्ताओं का {consumer}",
    "Cancellation rate {business} vs {consumer}": "रद्दीकरण दर {business}, जबकि उपभोक्ताओं की {consumer}",
    "Test whether business buyers can be grown": "परखें कि क्या व्यावसायिक ख़रीदार बढ़ाए जा सकते हैं",
    "Business orders are a very small share of revenue but have a higher average value.":
        "व्यावसायिक ऑर्डर राजस्व का बहुत छोटा हिस्सा हैं, लेकिन उनका औसत मूल्य ज़्यादा है।",
    # ------------------------------------------------------------ report
    "# E-commerce Analytics Report": "# ई-कॉमर्स विश्लेषण रिपोर्ट",
    "Period: {start} to {end}": "अवधि: {start} से {end}",
    "start of data": "डेटा की शुरुआत",
    "end of data": "डेटा का अंत",
    "Dataset: {name}": "डेटासेट: {name}",
    "Generated: {time} UTC": "बनाई गई: {time} UTC",
    "No sales match the selected filters.": "चुने गए फ़िल्टर से कोई बिक्री मेल नहीं खाती।",
    "## Insights": "## निष्कर्ष",
    "## Recommendations": "## सुझाव",
    "No recommendation rule was triggered for this selection.": "इस चयन के लिए कोई सुझाव नियम लागू नहीं हुआ।",
    "{number}. **{title}** ({priority} priority). {rationale}": "{number}. **{title}** ({priority} प्राथमिकता)। {rationale}",
    "- **{title}: {value}.** {description}": "- **{title}: {value}।** {description}",
    "_All figures are calculated from the dataset for the selected filters. Net revenue is gross sales minus returns._":
        "_सभी आँकड़े चुने गए फ़िल्टर के लिए डेटासेट से निकाले गए हैं। शुद्ध राजस्व = सकल बिक्री में से वापसी घटाकर।_",
}


def english_plural(label: str) -> str:
    """'State' -> 'states', 'Country' -> 'countries', 'Size' -> 'sizes'."""
    word = label.lower()
    if word.endswith("y") and word[-2:-1] not in "aeiou":
        return word[:-1] + "ies"
    return word + ("es" if word.endswith(("s", "x", "ch")) else "s")


class Wording:
    """Turns an English template and its numbers into a sentence in the chosen language."""

    def __init__(self, lang: str = "en"):
        self.lang = lang if lang in LANGUAGES else "en"
        self.hindi = self.lang == "hi"

    def __call__(self, template: str, **values) -> str:
        if self.hindi:
            template = HI.get(template, template)
        return template.format(**values) if values else template

    def word(self, text: str) -> str:
        """A column label or fixed value on its own ('State', 'High')."""
        return HI_WORDS.get(text, text) if self.hindi else text

    def lower(self, label: str) -> str:
        return self.word(label) if self.hindi else label.lower()

    def plural(self, label: str, oblique: bool = False) -> str:
        """'states' in English. Hindi keeps the basic form ("5 राज्य") except before a postposition ("राज्यों में")."""
        if not self.hindi:
            return english_plural(label)
        return HI_OBLIQUE_PLURALS.get(label, self.word(label)) if oblique else self.word(label)

    def month(self, label: str) -> str:
        """'Apr 2022' -> 'अप्रैल 2022' in Hindi."""
        if not self.hindi:
            return label
        name, _, year = str(label).partition(" ")
        return f"{HI_MONTHS.get(name, name)} {year}".strip()
