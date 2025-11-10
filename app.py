from flask import Flask, render_template, request, jsonify
import re

app = Flask(__name__)


def clean_sql_query(query: str, method: str = "remove_newlines") -> str:
    """
    Clean / format SQL query based on selected method.

    Methods:
    - remove_newlines: collapse all whitespace into single spaces (one-line SQL)
    - remove_extra_whitespace: normalize whitespace but keep it readable
    - format_sql: expand escaped \n and place common clauses on new lines
    """
    if not query:
        return ""

    try:
        # Turn literal "\n" and "\t" into actual newlines / indents if they exist
        normalized = query.replace("\\n", "\n").replace("\\t", "    ")

        if method == "remove_newlines":
            # Single line — collapse all whitespace
            cleaned = re.sub(r"\s+", " ", normalized).strip()

        elif method == "remove_extra_whitespace":
            # Normalize spaces, but keep as one logical block
            cleaned = " ".join(normalized.split())

        elif method == "format_sql":
            q = normalized.strip()

            # Ensure we're working on one space normalized text first
            # but keep real newlines
            q = re.sub(r"[ \t]+", " ", q)

            # Put common clauses on new lines
            keywords = [
                "select",
                "from",
                "where",
                "group by",
                "having",
                "order by",
                "limit",
                "inner join",
                "left join",
                "right join",
                "full join",
            ]

            # Work on a lowercase copy to find positions, but replace preserving original
            for kw in keywords:
                pattern = re.compile(r"\b" + kw + r"\b", re.IGNORECASE)
                q = pattern.sub(lambda m: "\n" + m.group(0).upper(), q)

            # Clean extra newlines
            q = re.sub(r"\n+", "\n", q)

            # Indent lines after SELECT for readability (very light-touch)
            lines = []
            for i, line in enumerate(q.split("\n")):
                line = line.strip()
                if i > 0 and not re.match(r"^(SELECT|FROM|WHERE|GROUP BY|HAVING|ORDER BY|LIMIT|INNER JOIN|LEFT JOIN|RIGHT JOIN|FULL JOIN)\b", line, re.IGNORECASE):
                    line = "    " + line
                lines.append(line)

            cleaned = "\n".join(lines).strip()

        else:
            cleaned = normalized.strip()

        return cleaned

    except Exception as e:
        return f"Error cleaning query: {str(e)}"


@app.route("/", methods=["GET", "POST"])
def index():
    """
    Main route: supports normal form POST and shows last result.
    Drag & drop uses /api/clean via fetch() on the frontend.
    """
    cleaned_query = ""
    original_query = ""
    method = "remove_newlines"

    if request.method == "POST":
        original_query = request.form.get("sql_query", "")
        method = request.form.get("cleaning_method", "remove_newlines")
        cleaned_query = clean_sql_query(original_query, method)

    return render_template(
        "index.html",
        cleaned_query=cleaned_query,
        original_query=original_query,
        method=method,
    )


@app.route("/api/clean", methods=["POST"])
def api_clean_query():
    """
    API endpoint for AJAX / drag-and-drop usage.
    Accepts JSON: { "query": "...", "method": "..." }
    """
    if request.is_json:
        data = request.get_json()
    else:
        data = request.form

    query = data.get("query", "") or ""
    method = data.get("method", "remove_newlines")

    cleaned_query = clean_sql_query(query, method)

    return jsonify(
        {
            "original_query": query,
            "cleaned_query": cleaned_query,
            "method": method,
        }
    )


if __name__ == "__main__":
    # Run on all addresses, port 5000
    app.run(debug=True, host="0.0.0.0", port=5000)
