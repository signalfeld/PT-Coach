import pandas as pd
from . import minsearch
from pathlib import Path

def load_index(data_path: str | None = None):

    # resolve data path relative to project root
    if data_path is None:
        data_path = Path(__file__).resolve().parents[1] / 'data' / 'data.csv'
    else:
        data_path = Path(data_path)

    #read data
    df = pd.read_csv(data_path, sep=',', quoting=1)
    documents = df.to_dict(orient='records')

    #create index of data for minsearch
    index = minsearch.Index(
        text_fields =
            [
                'exercise_name',
                'type_of_activity',
                'type_of_equipment',
                'body_part',
                'type',
                'muscle_groups_activated',
                'instructions'
            ],
        keyword_fields=['id']
    )
    #fit index of data for minsearch
    index.fit(documents)

    return index
