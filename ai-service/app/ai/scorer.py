def calculate_score(

    amount_match:float,

    date_match:float,

    content_match:float

):


    score = (

        amount_match * 0.5

        +

        date_match * 0.2

        +

        content_match * 0.3

    )


    return round(

        score,

        2

    )





def analyze_match(

    amount_match,

    date_match,

    content_match

):


    return {


        "amountMatch":

            amount_match,


        "dateMatch":

            date_match,


        "contentMatch":

            content_match,


        "score":

            calculate_score(

                amount_match,

                date_match,

                content_match

            )


    }