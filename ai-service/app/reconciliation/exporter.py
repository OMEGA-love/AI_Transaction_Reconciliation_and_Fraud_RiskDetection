import pandas as pd


def export_result(
    result,
    output_file
):

    df = pd.DataFrame(result)

    df.to_csv(
        output_file,
        index=False
    )

    return df