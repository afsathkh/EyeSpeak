"""Small, testable sentence buffer."""
class SentenceBuilder:
    def __init__(self): self.text = ""
    def add(self, value):
        if value == "Space":
            if self.text and not self.text.endswith(" "): self.text += " "
        elif value == "Backspace": self.text = self.text[:-1]
        elif value == "Clear": self.text = ""
        elif value == "Enter": self.text += "\n"
        elif value == "Speak": pass
        else: self.text += value
        return self.text
    def replace(self, value): self.text = value; return self.text
