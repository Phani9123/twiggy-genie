
def field(kind, description, **extra):
    return {
        "type": kind,
        "description": description,
        **extra,
    }


def declaration(
    name,
    description,
    properties=None,
    required=None,
):

    return {
        "name": name,
        "description": description,
        "parameters": {
            "type": "OBJECT",
            "properties": properties or {},
            "required": required or [],
        },
    }


TOOLS = [
    {
        "functionDeclarations": [

            declaration(
                "search_restaurants",
                "Search suitable open restaurants "
                "and dishes using user preferences.",
                {
                    "cuisine": field(
                        "STRING", "Cuisine name"
                    ),
                    "query": field(
                        "STRING", "Dish or restaurant name"
                    ),
                    "max_price": field(
                        "INTEGER", "Maximum dish price in INR"
                    ),
                    "min_rating": field(
                        "NUMBER", "Minimum restaurant rating"
                    ),
                    "max_eta": field(
                        "INTEGER", "Maximum delivery minutes"
                    ),
                    "min_spice": field(
                        "INTEGER", "Minimum spice level 0-5"
                    ),
                    "veg_only": field(
                        "BOOLEAN", "Vegetarian dishes only"
                    ),
                    "limit": field(
                        "INTEGER", "Maximum restaurants"
                    ),
                },
            ),

            declaration(
                "get_menu",
                "Get compatible dishes from a restaurant.",
                {
                    "restaurant_id": field(
                        "STRING", "Actual restaurant ID"
                    ),
                },
                ["restaurant_id"],
            ),

            declaration(
                "add_to_cart",
                "Add, update or remove a cart item.",
                {
                    "dish_id": field(
                        "STRING", "Actual dataset dish ID"
                    ),
                    "quantity": field(
                        "INTEGER", "Item quantity"
                    ),
                    "operation": field(
                        "STRING",
                        "Cart operation",
                        enum=["add", "set", "remove"],
                    ),
                },
                ["dish_id"],
            ),

            declaration(
                "view_cart",
                "View current cart and total price.",
            ),

            declaration(
                "preview_order",
                "Generate checkout preview. "
                "The application handles confirmation.",
            ),

            declaration(
                "track_order",
                "Track an existing order.",
                {
                    "order_id": field(
                        "STRING", "Actual order ID"
                    ),
                },
                ["order_id"],
            ),

            declaration(
                "cancel_order",
                "Cancel an order when explicitly requested.",
                {
                    "order_id": field(
                        "STRING", "Actual order ID"
                    ),
                },
                ["order_id"],
            ),
        ]
    }
]
