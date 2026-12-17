"""Local SVM demonstration. No browser, server, database or network needed."""
import argparse
from pathlib import Path
import joblib
import pandas as pd

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--age', type=int, required=True, help='Completed months (0 to 59)')
    parser.add_argument('--sex', type=int, choices=[1,2], required=True, help='Survey sex code')
    parser.add_argument('--weight', type=float, required=True, help='Kilograms')
    parser.add_argument('--height', type=float, required=True, help='Centimetres')
    a = parser.parse_args()
    if not 0 <= a.age <= 59:
        parser.error('Only ages 0 to 59 months can be scored.')
    if not 2 <= a.weight <= 25 or not 40 <= a.height <= 130:
        parser.error('Enter weight from 2 to 25 kg and height from 40 to 130 cm.')

    bundle = joblib.load(Path(__file__).with_name('nutricare_svm.joblib'))
    model = bundle['model']
    locations = model.named_steps['prep'].named_transformers_['cat'].categories_[1]
    rows = [[a.age, a.weight, a.height, a.sex, place] for place in locations]
    data = pd.DataFrame(rows, columns=bundle['num_cols'] + bundle['cat_cols'])
    score = model.predict_proba(data)[:,1].mean()
    print('Training data:', bundle['source'])
    print('Fitted classifier:', model.named_steps['clf'])
    print('Support vectors per class:', model.named_steps['clf'].n_support_)
    print('Original test accuracy: {:.2%}'.format(bundle['metrics']['accuracy']))
    print('Demo score averaged across {} survey locations: {:.1%}'.format(len(rows),score))
    print('Demo band:', 'High' if score>=.7 else 'Moderate' if score>=.4 else 'Low')

if __name__ == '__main__':
    main()
