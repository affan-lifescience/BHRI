"""Source connectors: each one builds URLs and turns responses into common records."""
import json, logging, re, threading, time, urllib.error, urllib.parse, urllib.request
from datetime import datetime, timezone

log = logging.getLogger("connectors")
TTL = 3600
MAX_CACHE = 500


class BadQuery(ValueError):
    """The visitor's input is not usable."""


class NotFound(Exception):
    """The source works but has nothing under this name or code."""


class SourceError(Exception):
    """The source failed or returned something unexpected."""


def http_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "BioResearchIntelligence/0.1",
                                                   "Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=45) as response:
        data = json.loads(response.read().decode("utf-8"))
        found = re.search(r'[?&]cursor=([^&>]+)[^>]*>;\s*rel="next"', response.headers.get("Link", ""))
        if found:
            data["_next"] = urllib.parse.unquote(found.group(1))
        return data


def q(text):
    return urllib.parse.quote(text, safe="")


class Connector:
    name = licence = ""
    min_interval = 0.2      # seconds between requests to one source
    pattern = None          # optional regex the query must match
    missing_codes = ()      # HTTP codes this source uses for an unknown name

    def __init__(self, fetch=http_json):
        self.fetch, self.cache = fetch, {}
        self.lock, self.last = threading.Lock(), 0.0

    def get(self, url):
        for attempt in (1, 2):
            with self.lock:
                wait = self.last + self.min_interval - time.monotonic()
                if wait > 0:
                    time.sleep(wait)
                self.last = time.monotonic()
            try:
                return self.fetch(url)
            except urllib.error.HTTPError as exc:
                if exc.code in self.missing_codes:
                    raise NotFound(f"{self.name} has no record for that name") from exc
                log.warning("%s attempt %d: HTTP %d", self.name, attempt, exc.code)
                error = exc
            except Exception as exc:
                log.warning("%s attempt %d failed: %s", self.name, attempt, exc)
                error = exc
        raise SourceError(f"{self.name} did not respond") from error

    def search(self, query, cursor=""):
        query = query.strip()
        if cursor and not re.fullmatch(r"[A-Za-z0-9+/=_*!-]{1,200}", cursor):
            raise BadQuery("Not a valid page cursor")
        if not query or len(query) > 200 or (self.pattern and not re.fullmatch(self.pattern, query)):
            raise BadQuery(f"Not a valid query for {self.name}")
        key = (query, cursor)
        hit = self.cache.get(key)
        if hit and time.time() - hit[0] < TTL:
            return {**hit[1], "cached": True}
        try:
            records, following = self.records(query, cursor)
        except NotFound:
            raise
        except Exception as exc:
            if hit:                      # fallback: older data, clearly flagged
                return {**hit[1], "cached": True, "stale": True}
            log.warning("%s: %s", self.name, exc)
            raise SourceError(f"{self.name} is unavailable or changed its format") from exc
        result = {"source": self.name, "licence": self.licence, "records": records,
                  "retrieved_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                  "cached": False, "next": following}
        if len(self.cache) >= MAX_CACHE:
            self.cache.pop(next(iter(self.cache)), None)
        self.cache[key] = (time.time(), result)
        return result


def record(ident, title, detail, url):
    return {"id": str(ident), "title": title, "detail": detail, "url": url}


class EuropePMC(Connector):
    name, licence = "Europe PMC", "Publications keep their own copyright"

    def records(self, query, cursor):
        data = self.get("https://www.ebi.ac.uk/europepmc/webservices/rest/search"
                        f"?format=json&pageSize=10&query={q(query)}&cursorMark={q(cursor or '*')}")
        out = [record(r["id"], r.get("title", "Untitled"),
                       f"{r.get('authorString', '')} {r.get('pubYear', '')}".strip(),
                       f"https://europepmc.org/article/{r['source']}/{r['id']}")
                for r in data["resultList"]["result"]]
        mark = data.get("nextCursorMark")
        return out, mark if len(out) == 10 and mark != cursor else None


class UniProt(Connector):
    name, licence = "UniProt", "CC BY 4.0"

    def records(self, query, cursor):
        data = self.get("https://rest.uniprot.org/uniprotkb/search?format=json&size=10"
                        f"&query={q(query)}" + (f"&cursor={q(cursor)}" if cursor else ""))
        out = []
        for r in data["results"]:
            desc = r.get("proteinDescription", {}).get("recommendedName", {})
            acc = r["primaryAccession"]
            out.append(record(acc, desc.get("fullName", {}).get("value", r.get("uniProtkbId", acc)),
                              r.get("organism", {}).get("scientificName", ""),
                              f"https://www.uniprot.org/uniprotkb/{acc}"))
        return out, data.get("_next")


class NCBIGene(Connector):
    name, licence = "NCBI Gene", "NCBI policies"
    min_interval = 0.35     # stays under 3 requests per second without a key

    def records(self, query, cursor):
        start = int(cursor) if cursor.isdigit() else 0
        base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
        common = "db=gene&retmode=json&tool=bioresearch_intelligence"
        found = self.get(f"{base}esearch.fcgi?{common}&retmax=10&retstart={start}&term={q(query)}")["esearchresult"]
        ids = found["idlist"]
        if not ids:
            return [], None
        data = self.get(f"{base}esummary.fcgi?{common}&id={','.join(ids)}")["result"]
        out = [record(i, data[i]["name"],
                       f"{data[i].get('description', '')} ({data[i]['organism']['scientificname']})",
                       f"https://www.ncbi.nlm.nih.gov/gene/{i}") for i in ids]
        more = start + len(ids) < int(found["count"])
        return out, str(start + len(ids)) if more else None


class Ensembl(Connector):
    name, licence = "Ensembl", "Ensembl data terms"
    missing_codes = (400, 404)
    pattern = r"[A-Za-z0-9._-]{1,30}"

    def records(self, query, cursor):
        r = self.get(f"https://rest.ensembl.org/lookup/symbol/homo_sapiens/{q(query)}"
                     "?content-type=application/json")
        return [record(r["id"], r.get("display_name", query),
                       f"Human, chromosome {r['seq_region_name']}: {r['start']}-{r['end']} ({r['assembly_name']})",
                       f"https://www.ensembl.org/Homo_sapiens/Gene/Summary?g={r['id']}")], None


class WorldBank(Connector):
    name, licence = "World Bank", "CC BY 4.0 unless labelled otherwise"
    pattern = r"[A-Za-z]{3}"

    def records(self, query, cursor):
        data = self.get(f"https://api.worldbank.org/v2/country/{query.upper()}"
                        "/indicator/SH.STA.DIAB.ZS?format=json&per_page=100")
        if any(m.get("id") == "120" for m in data[0].get("message", [])):
            raise NotFound("World Bank does not recognise that country code")
        return [record(f"{query.upper()}-{r['date']}", f"{r['date']}: {r['value']}%",
                       "Diabetes prevalence, % of population ages 20 to 79, all types",
                       "https://data.worldbank.org/indicator/SH.STA.DIAB.ZS")
                for r in data[1] or [] if r["value"] is not None], None


class WHO(Connector):
    name, licence = "WHO GHO", "Terms to confirm"
    pattern = r"[A-Za-z0-9 -]{2,60}"

    def records(self, query, cursor):
        flt = q(f"contains(IndicatorName,'{query}')")
        data = self.get(f"https://ghoapi.azureedge.net/api/Indicator?$top=10&$filter={flt}")
        return [record(r["IndicatorCode"], r["IndicatorName"], "Indicator definition",
                       "https://www.who.int/data/gho") for r in data["value"]], None


def build(fetch=http_json):
    # WHO is left out until its reuse terms are confirmed; do not register it before then.
    return {key: cls(fetch) for key, cls in [
        ("literature", EuropePMC), ("protein", UniProt), ("gene", NCBIGene),
        ("genome", Ensembl), ("health", WorldBank)]}
