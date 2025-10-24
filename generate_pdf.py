import json
from fpdf import FPDF

# Load sentiment analysis results
with open('sentiment_analysis_results.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

# Create PDF
pdf = FPDF()
pdf.add_page()

# Title
pdf.set_font("Helvetica", "B", 16)
pdf.cell(0, 10, "Sentiment Analysis Report for Timnas Indonesia", ln=1, align='C')
pdf.ln(10)

# Statistics
pdf.set_font("Helvetica", "B", 14)
pdf.cell(0, 10, "Statistics Summary", ln=1, align='L')
pdf.set_font("Helvetica", size=12)
pdf.cell(0, 10, f"Total Tweets Analyzed: {data['statistics']['total']}", ln=1, align='L')
pdf.cell(0, 10, f"Positive: {data['statistics']['positif']}", ln=1, align='L')
pdf.cell(0, 10, f"Negative: {data['statistics']['negatif']}", ln=1, align='L')
pdf.cell(0, 10, f"Neutral: {data['statistics']['netral']}", ln=1, align='L')
pdf.ln(10)

# Results
pdf.set_font("Helvetica", "B", 14)
pdf.cell(0, 10, "Detailed Results", ln=1, align='L')
pdf.ln(5)

for i, result in enumerate(data['results'], start=1):
    orig_text = ''.join(c for c in result['original_text'] if c.isascii())
    clean_text = ''.join(c for c in result['cleaned_text'] if c.isascii())
    pos_tokens = ', '.join(''.join(c for c in t if c.isascii()) for t in result['positive_tokens'])
    neg_tokens = ', '.join(''.join(c for c in t if c.isascii()) for t in result['negative_tokens'])
    sentiment = result['sentiment'].capitalize()

    pdf.set_font("Helvetica", "B", 12)
    pdf.cell(0, 10, f"Tweet {i}:", ln=1, align='L')
    pdf.set_font("Helvetica", size=10)
    pdf.multi_cell(185, 7, f"Original Text: {orig_text}")
    pdf.multi_cell(185, 7, f"Cleaned Text: {clean_text}")
    pdf.multi_cell(185, 7, f"Sentiment: {sentiment}")
    pdf.multi_cell(185, 7, f"Positive Score: {result['positive_score']}, Negative Score: {result['negative_score']}")
    pdf.multi_cell(185, 7, f"Positive Tokens: {pos_tokens}")
    pdf.multi_cell(185, 7, f"Negative Tokens: {neg_tokens}")
    pdf.ln(5)

# Save PDF
pdf.output("sentiment_analysis_report.pdf")
