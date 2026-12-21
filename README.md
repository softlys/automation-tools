# Telegram Update Audit

Audit a saved Telegram update batch for duplicates and gaps. Runs locally with Python 3.10+ and the standard library.

![Sample report](preview.png)

## Run from the repository root

```sh
python -m unittest
python report.py sample.json
```

Open report.html in a browser. Each successful run replaces that file. Substitute your own UTF-8 JSON path for sample.json.

## Input

Save a JSON array of update objects locally. For a getUpdates response use its result array. Only update_id is read. Keep private exports outside the repository.

## How the code works

[report.py](report.py) parses the file and passes the array to analyze in [model.py](model.py). Invalid input stops the run before writing. A previous report may still exist.

Counter records delivery counts. Sorting unique IDs makes the result independent of arrival order. Adjacent IDs reveal missing ranges without allocating a list of missing numbers.

## Reading the sample

101 appears twice. IDs 102 and 103 are absent from this sample. A gap alone cannot prove message loss because filtering or an incomplete export can also explain it.

## Testing

[test_model.py](test_model.py) checks the rules directly without opening a browser. The generated report is static and contains no scripts.
