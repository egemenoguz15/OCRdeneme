from abc import ABC, abstractmethod

class PrimaryModelAdapter(ABC):
    @abstractmethod
    def extract(self, image_path: str, defined_expense_types: list) -> dict:
        """
        Görüntüyü okur ve Bölüm 14 şemasına uygun dict döndürür.
        """
        pass

class SecondaryModelAdapter(ABC):
    @abstractmethod
    def extract_general_fields(self, image_path: str) -> dict:
        """
        Yalnızca genel alanları çıkarır: 
        CompanyName, ReceiptDate, TotalAmountWithVAT, AverageVATPercentage, Currency.
        Okunamayan alan için None döndürür.
        """
        pass
