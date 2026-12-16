import pytesseract
pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
import cv2

#Read image
easy_text_path = "image.png"
easy_img = cv2.imread(easy_text_path)

#convert to text
text =pytesseract.image_to_string(easy_img)
print(text)