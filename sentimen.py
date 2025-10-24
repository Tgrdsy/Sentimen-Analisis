import json
import re
from openpyxl import load_workbook
from collections import defaultdict
from Sastrawi.Stemmer.StemmerFactory import StemmerFactory
import os

class SimpleSentimentAnalyzer:

    def __init__(self, excel_path='sentimen_dict.xlsx', lexicon_path='Indonesia-Public-Election-Twitter-Sentiment-Analysis/Helpers/Data Helper/'):
        """Inisialisasi dengan memuat kamus sentimen dari file Excel dan lexicon dataset"""
        try:
            wb = load_workbook(filename=excel_path)
            sheet = wb.active

            # Header di baris pertama: pos neg
            self.positive_words = []
            self.negative_words = []

            for row in sheet.iter_rows(min_row=2, values_only=True):
                pos_word, neg_word = row
                if pos_word:
                    self.positive_words.append(pos_word.lower())
                if neg_word:
                    self.negative_words.append(neg_word.lower())

        except FileNotFoundError:
            print(f"File {excel_path} tidak ditemukan.")
            self.positive_words = []
            self.negative_words = []
        except Exception as e:
            print(f"Error membaca Excel: {e}")
            self.positive_words = []
            self.negative_words = []

        # Load advanced lexicon from dataset
        self.senti_pos = {}
        self.senti_neg = {}
        self.negasi = set()
        self.booster = {}

        # Load s-pos.txt
        try:
            with open(os.path.join(lexicon_path, 's-pos.txt'), 'r', encoding='utf-8') as f:
                for line in f:
                    word = line.strip().lower()
                    if word:
                        self.senti_pos[word] = 1  # default score 1
        except FileNotFoundError:
            print("s-pos.txt tidak ditemukan.")

        # Load s-neg.txt
        try:
            with open(os.path.join(lexicon_path, 's-neg.txt'), 'r', encoding='utf-8') as f:
                for line in f:
                    word = line.strip().lower()
                    if word:
                        self.senti_neg[word] = -1  # default score -1
        except FileNotFoundError:
            print("s-neg.txt tidak ditemukan.")

        # Load negatingword.txt
        try:
            with open(os.path.join(lexicon_path, 'negatingword.txt'), 'r', encoding='utf-8') as f:
                for line in f:
                    word = line.strip().lower()
                    if word:
                        self.negasi.add(word)
        except FileNotFoundError:
            print("negatingword.txt tidak ditemukan.")

        # Load boosterwords_id.txt
        try:
            with open(os.path.join(lexicon_path, 'boosterwords_id.txt'), 'r', encoding='utf-8') as f:
                for line in f:
                    parts = line.strip().split(':')
                    if len(parts) == 2:
                        word, score_str = parts
                        word = word.strip().lower()
                        score = float(score_str.strip())
                        self.booster[word] = score
        except FileNotFoundError:
            print("boosterwords_id.txt tidak ditemukan.")

        # Inisialisasi stemmer Sastrawi
        factory = StemmerFactory()
        self.stemmer = factory.create_stemmer()
    

    def preprocess_text(self, text):
        """Preprocessing teks dengan tokenisasi sederhana dan stemming"""
        # Case folding
        text = text.lower()

        # Tokenisasi sederhana dengan regex (memisahkan berdasarkan kata)
        tokens = re.findall(r'\b\w+\b', text)

        # Stemming menggunakan Sastrawi
        stemmed_tokens = [self.stemmer.stem(token) for token in tokens]

        return stemmed_tokens

    def scores_sentiment(self, words):
        """Fungsi scoring sentimen dengan negasi dan booster, hitung bobot total"""
        total_positive_score = 0
        total_negative_score = 0
        positive_tokens = []
        negative_tokens = []

        for i, word in enumerate(words):
            score = 0

            # Check negasi (cek kata sebelumnya)
            if i > 0 and words[i-1] in self.negasi:
                score = -1  # jika ada negasi, set negatif
            elif word in self.senti_pos:
                score = self.senti_pos[word]
            elif word in self.senti_neg:
                score = self.senti_neg[word]

            # Check booster (cek kata sebelum atau sesudah)
            if i > 0 and words[i-1] in self.booster:
                score *= self.booster[words[i-1]]
            elif i < len(words) - 1 and words[i+1] in self.booster:
                score *= self.booster[words[i+1]]

            # Hitung bobot total
            if score > 0:
                total_positive_score += score
                positive_tokens.append(word)
            elif score < 0:
                total_negative_score += abs(score)  # bobot negatif selalu positif absolute
                negative_tokens.append(word)

        # Sentiment berdasarkan bobot total
        if total_positive_score > total_negative_score:
            sentiment = "positif"
        elif total_negative_score > total_positive_score:
            sentiment = "negatif"
        else:
            sentiment = "netral"

        return sentiment, total_positive_score, total_negative_score, positive_tokens, negative_tokens

    def analyze_comment(self, text):
        """Analisis komentar tunggal dengan tokenisasi, stemming, dan scoring lanjutan"""
        # Preprocessing: tokenisasi dan stemming (but keep original for negasi/booster check?)
        # Untuk negasi/booster, lebih baik gunakan stemmed tokens tapi dengan posisi
        tokens = self.preprocess_text(text)
        clean_text = ' '.join(tokens)  # Gabung kembali menjadi string untuk output

        # Analisis sentimen dengan scoring lanjutan
        sentiment, total_pos_score, total_neg_score, pos_tokens, neg_tokens = self.scores_sentiment(tokens)

        return sentiment, clean_text, total_pos_score, total_neg_score, pos_tokens, neg_tokens

    def analyze_from_json(self, json_path):
        """Membaca komentar dari file JSON dan analisis satu per satu"""
        try:
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
        except FileNotFoundError:
            print(f"File {json_path} tidak ditemukan.")
            return None
        except json.JSONDecodeError:
            print("Format JSON tidak valid.")
            return None

        # Inisialisasi counter
        stats = defaultdict(int)
        results = []

        for item in data:
            text = item.get("text", "")
            sentiment, cleaned, total_pos_score, total_neg_score, pos_tokens, neg_tokens = self.analyze_comment(text)
            stats[sentiment] += 1

            result_item = {
                "original_text": text,
                "cleaned_text": cleaned,
                "sentiment": sentiment,
                "positive_score": total_pos_score,
                "negative_score": total_neg_score,
                "positive_tokens": pos_tokens,
                "negative_tokens": neg_tokens
            }
            results.append(result_item)

        # Return results in JSON format
        output = {
            "statistics": {
                "positif": stats["positif"],
                "negatif": stats["negatif"],
                "netral": stats["netral"],
                "total": len(data)
            },
            "results": results
        }

        return output


if __name__ == "__main__":
    # Initialize analyzer with Excel file and advanced lexicon
    analyzer = SimpleSentimentAnalyzer('sentimen_dict.xlsx', lexicon_path='Indonesia-Public-Election-Twitter-Sentiment-Analysis/Helpers/Data Helper/')
    print(f"Positive words loaded from Excel: {len(analyzer.positive_words)}")
    print(f"Negative words loaded from Excel: {len(analyzer.negative_words)}")
    print(f"Advanced positive lexicon: {len(analyzer.senti_pos)}")
    print(f"Advanced negative lexicon: {len(analyzer.senti_neg)}")
    print(f"Negation words: {len(analyzer.negasi)}")
    print(f"Booster words: {len(analyzer.booster)}")

    json_file = "tweets_timnas_indonesia.json"  # ganti sesuai file kamu
    result = analyzer.analyze_from_json(json_file)

    if result:
        # Save to JSON file
        output_file = "sentiment_analysis_results.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)

        print(f"\nHASIL ANALISIS SENTIMEN KOMENTAR:")
        print("=" * 60)
        print(f"Total komentar: {result['statistics']['total']}")
        print(f"Positif: {result['statistics']['positif']}")
        print(f"Negatif: {result['statistics']['negatif']}")
        print(f"Netral: {result['statistics']['netral']}")
        print(f"Hasil telah disimpan ke: {output_file}")

        # Display first 5 results as example
        print("\nCONTOH HASIL ANALISIS:")
        for i, item in enumerate(result['results'][:5], 1):
            print(f"{i}. {item['original_text'][:50]}{'...' if len(item['original_text']) > 50 else ''}")
            print(f"   Sentimen: {item['sentiment']}")
