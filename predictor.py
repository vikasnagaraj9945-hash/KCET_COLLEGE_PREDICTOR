from database import get_connection


# =========================================================
# CATEGORY MAPPING
# =========================================================

CATEGORY_MAPPING = {

    "GM": ["GM", "GMK", "GMR"],

    "SC": ["SCG", "SCK", "SCR"],

    "ST": ["STG", "STK", "STR"],

    "1": ["1G", "1K", "1R"],

    "2A": ["2AG", "2AK", "2AR"],

    "2B": ["2BG", "2BK", "2BR"],

    "3A": ["3AG", "3AR"],

    "3B": ["3BG", "3BK", "3BR"]
}


# =========================================================
# PREDICT COLLEGES
# =========================================================

def predict_colleges(rank, category, branch):

    connection = None
    cursor = None

    try:

        connection = get_connection()

        cursor = connection.cursor(dictionary=True)

        # =================================================
        # GET CATEGORY CODES
        # =================================================

        categories = CATEGORY_MAPPING.get(
            category,
            [category]
        )

        placeholders = ",".join(
            ["%s"] * len(categories)
        )

        # =================================================
        # GET SELECTED BRANCH ONLY
        # =================================================

        query = f"""
            SELECT
                college_code,
                college_name,
                branch,
                category,
                round,
                cutoff_rank,
                district,
                year
            FROM cutoffs
            WHERE category IN ({placeholders})
              AND TRIM(branch) = TRIM(%s)
              AND year = (
                  SELECT MAX(year)
                  FROM cutoffs
                  WHERE TRIM(branch) = TRIM(%s)
              )
            ORDER BY cutoff_rank ASC
        """

        values = categories + [
            branch,
            branch
        ]

        cursor.execute(
            query,
            values
        )

        colleges = cursor.fetchall()

        # =================================================
        # COMBINE DUPLICATE COLLEGES
        # =================================================
        #
        # One college may have:
        #
        # SCG
        # SCK
        # SCR
        #
        # We want the college only ONCE.
        #
        # =================================================

        unique_colleges = {}

        for college in colleges:

            college_code = college["college_code"]

            cutoff = int(
                college["cutoff_rank"]
            )

            if college_code not in unique_colleges:

                unique_colleges[college_code] = college

            else:

                existing_cutoff = int(
                    unique_colleges[college_code]["cutoff_rank"]
                )

                # Keep the highest cutoff
                if cutoff > existing_cutoff:

                    unique_colleges[college_code] = college

        colleges = list(
            unique_colleges.values()
        )

        # =================================================
        # CALCULATE PREDICTION
        # =================================================

        results = []

        for college in colleges:

            cutoff = int(
                college["cutoff_rank"]
            )

            # =================================================
            # STUDENT RANK IS BETTER THAN CUTOFF
            # =================================================

            if rank <= cutoff:

                score = (
                    (cutoff - rank)
                    / cutoff
                ) * 100

                # ---------------------------------------------
                # HIGH CHANCE
                # ---------------------------------------------

                if rank <= cutoff * 0.70:

                    preference = "Highly Preferred"

                # ---------------------------------------------
                # GOOD CHANCE
                # ---------------------------------------------

                elif rank <= cutoff * 0.85:

                    preference = "Preferred"

                # ---------------------------------------------
                # POSSIBLE
                # ---------------------------------------------

                else:

                    preference = "Possible"

            # =================================================
            # STUDENT RANK IS WORSE THAN CUTOFF
            # =================================================

            else:

                difference = rank - cutoff

                percentage_difference = (
                    difference / cutoff
                ) * 100

                score = 0

                # ---------------------------------------------
                # CLOSE TO CUTOFF
                # ---------------------------------------------

                if percentage_difference <= 10:

                    preference = "Low Chance"

                # ---------------------------------------------
                # FARTHER FROM CUTOFF
                # ---------------------------------------------

                elif percentage_difference <= 25:

                    preference = "Very Low Chance"

                # ---------------------------------------------
                # VERY UNLIKELY
                # ---------------------------------------------

                else:

                    preference = "Unlikely"

            # =================================================
            # SAVE SCORE
            # =================================================

            college["prediction_score"] = round(
                score,
                2
            )

            college["preference"] = preference

            # Difference from student's rank

            college["rank_difference"] = abs(
                cutoff - rank
            )

            results.append(
                college
            )

        # =================================================
        # SORT RESULTS
        # =================================================

        preference_order = {

            "Highly Preferred": 1,

            "Preferred": 2,

            "Possible": 3,

            "Low Chance": 4,

            "Very Low Chance": 5,

            "Unlikely": 6
        }

        results.sort(
            key=lambda x: (
                preference_order.get(
                    x["preference"],
                    99
                ),

                int(
                    x["cutoff_rank"]
                )
            )
        )

        # =================================================
        # RETURN ALL COLLEGES
        # =================================================

        return results

    except Exception as e:

        print(
            "Prediction database error:",
            e
        )

        return []

    finally:

        if cursor:

            cursor.close()

        if connection:

            connection.close()