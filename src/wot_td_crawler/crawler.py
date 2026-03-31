from urllib.request import urlopen
import rdflib


def parse_td(rdf_data: str) -> rdflib.Graph | None:
    """
    Parse RDF string into an rdflib Graph.
    Tries several common RDF formats and returns the first successful result.

    Args:
        rdf_data: RDF content as a string.

    Returns:
        A parsed graph with common namespaces bound.
    """
    supported_formats = ["json-ld", "turtle", "xml", "nt", "n3"]
    parsed_successfully = False
    for format in supported_formats:
        try:
            temp_graph = rdflib.Graph()
            temp_graph.parse(data=rdf_data, format=format)

            # If parsing succeeds without an exception
            rdf_graph = temp_graph
            parsed_successfully = True
            #print(f"Successfully parsed input data as {format}.")
            break
        except Exception as e:
            #print(f"Attempt to parse as '{format}' failed: {e}")
            continue

    if not parsed_successfully:
        return None

    return rdf_graph

def fetch_data(url: str) -> str:
    with urlopen(url, timeout=10) as response:
        body = response.read()

        return body.decode("utf-8")

def query_td(rdf_data: rdflib.Graph):
    query = """
        PREFIX hctl: <https://www.w3.org/2019/wot/hypermedia#>

        SELECT ?link ?target ?rel
        WHERE {
        ?link hctl:hasRelationType ?rel ;
                hctl:hasTarget ?target .
        }
    """

    to_visit = []
    for row in rdf_data.query(query):
        if str(row.rel) == "relatedThingDescription":
            to_visit.append(str(row.target))

    return set(to_visit)


def crawl(start_url: str):
    # Raw TD documents found
    found_tds = set()

    # URLs already processed
    visited = set()

    # URLs still to process
    to_visit = {start_url}

    while to_visit:
        # Take one URL from the queue
        target_url = to_visit.pop()

        # Skip if already visited
        if target_url in visited:
            continue

        #print(f"Visiting: {target_url}")
        visited.add(target_url)

        try:
            # Fetch the current URL
            raw_data = fetch_data(target_url)
            found_tds.add(raw_data)

            # Parse RDF
            rdf_data = parse_td(raw_data)
            if rdf_data is None:
                #print(f"Could not parse RDF from: {target_url}")
                continue

            # Extract linked TDs
            new_urls = query_td(rdf_data)

            # Only add unseen URLs
            for url in new_urls:
                if url not in visited:
                    to_visit.add(url)

        except Exception as e:
            raise Exception(f"Error processing {target_url}: {e}")

        #print(f"Queued: {len(to_visit)}, Visited: {len(visited)}")

    return found_tds