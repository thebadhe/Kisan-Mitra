from .models import SearchArgs, SearchResults
from .public_http import SCHEME_DOMAINS

SCHEME_LINKS = (
    ("PM-KISAN · myScheme", "https://www.myscheme.gov.in/schemes/pm-kisan"),
    ("Agriculture Ministry schemes · myScheme", "https://www.myscheme.gov.in/search/ministry/Ministry%20Of%20Agriculture%20and%20Farmers%20Welfare"),
    ("Pradhan Mantri Fasal Bima Yojana", "https://pmfby.gov.in/"),
)


async def government_schemes(search, args: SearchArgs) -> SearchResults:
    return await search.official(args, SCHEME_DOMAINS, SCHEME_LINKS, "schemes")
