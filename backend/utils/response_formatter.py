from flask import jsonify


def success_response(data: dict, status: int = 200):
    """
    Return a successful JSON response.

    Args:
        data:   Dict to place under the "data" key.
        status: HTTP status code (default 200).
    """
    return jsonify({"success": True, "data": data}), status


def error_response(message: str, detail: str = "", status: int = 400):
    """
    Return an error JSON response.

    Args:
        message: Short human-readable error description.
        detail:  Optional longer detail string (e.g. exception message).
        status:  HTTP status code (default 400).
    """
    body = {"success": False, "error": message}
    if detail:
        body["detail"] = detail
    return jsonify(body), status