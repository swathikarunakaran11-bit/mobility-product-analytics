// Power Query (M) helper: update DataFolder parameter to your local dashboard\powerbi_data path
// Example: "C:\\Users\\admin\\.gemini\\antigravity\\scratch\\product-analytics-case-study\\dashboard\\powerbi_data\\"

let
    DataFolder = "C:\Users\admin\.gemini\antigravity\scratch\product-analytics-case-study\dashboard\powerbi_data\",

    LoadCsv = (fileName as text) as table =>
        let
            Source = Csv.Document(
                File.Contents(DataFolder & fileName),
                [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]
            ),
            PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true])
        in
            PromotedHeaders,

    dim_users = Table.TransformColumnTypes(LoadCsv("dim_users.csv"), {
        {"user_id", Int64.Type},
        {"signup_date", type date},
        {"cohort_month", type text},
        {"country", type text},
        {"platform", type text},
        {"channel", type text},
        {"age_group", type text},
        {"experiment_group", type text},
        {"features_adopted", Int64.Type}
    }),

    dim_date = Table.TransformColumnTypes(LoadCsv("dim_date.csv"), {
        {"date_key", type date},
        {"year", Int64.Type},
        {"quarter", type text},
        {"month_num", Int64.Type},
        {"month_name", type text},
        {"year_month", type text},
        {"day_of_week", type text}
    }),

    fact_orders = Table.TransformColumnTypes(LoadCsv("fact_orders.csv"), {
        {"order_id", Int64.Type},
        {"user_id", Int64.Type},
        {"order_date", type date},
        {"order_timestamp", type datetime},
        {"items_count", Int64.Type},
        {"order_value_usd", type number},
        {"payment_method", type text}
    }),

    fact_events = Table.TransformColumnTypes(LoadCsv("fact_events.csv"), {
        {"event_id", Int64.Type},
        {"user_id", Int64.Type},
        {"event_name", type text},
        {"event_date", type date},
        {"days_since_signup", Int64.Type},
        {"session_id", type text}
    })
in
    [
        dim_users = dim_users,
        dim_date = dim_date,
        fact_orders = fact_orders,
        fact_events = fact_events
    ]
