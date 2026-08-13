from pydantic import BaseModel, validator
from typing import List, Optional

def parse_strict_numeric(v: str) -> Optional[float]:
    """
    Sayısal alanlar mevcut entegrasyon sözleşmesi gereği string olarak taşınır.
    Hakem motoru bu değerleri katı bir ayrıştırıcıdan geçirir: ondalık ayırıcı nokta, binlik ayırıcı yok.
    Ayrıştırılamayan değer geçersiz çıktı sayılır. "Bilinmiyor" veya "Okunamıyor" ise None döner.
    """
    if v in ["Bilinmiyor", "Okunamıyor", ""]:
        return None
    try:
        if ',' in v:
            raise ValueError(f"Ondalık ayırıcı nokta olmalı, binlik ayırıcı kullanılmamalı: {v}")
        return float(v)
    except ValueError:
        raise ValueError(f"Geçersiz sayı formatı: {v}")

class Item(BaseModel):
    ItemIndex: int
    ProductName: str
    VATCost: str
    VATPercentage: str
    AmountWithVAT_TL: str

    @property
    def parsed_vat_cost(self) -> Optional[float]:
        return parse_strict_numeric(self.VATCost)

    @property
    def parsed_vat_percentage(self) -> Optional[float]:
        return parse_strict_numeric(self.VATPercentage)

    @property
    def parsed_amount_with_vat_tl(self) -> Optional[float]:
        return parse_strict_numeric(self.AmountWithVAT_TL)

class FieldConfidence(BaseModel):
    TotalAmountWithVAT: int
    TaxBase: int
    AverageVATPercentage: int
    ReceiptDate: int
    Currency: int

class ReceiptSchema(BaseModel):
    expenseIsValid: bool
    CompanyName: str
    ReceiptDate: str
    Currency: str
    TaxBase: str
    TotalAmountWithVAT: str
    AverageVATPercentage: str
    ExpenseType: str
    ClosestExpenseTypeName: str
    ClosestExpenseTypeId: int
    definedExpenseTypes: List[str]
    Items: List[Item]
    OCRAccuracy: str
    FieldConfidence: FieldConfidence
    ExpenseDocumentType: str

    @property
    def parsed_tax_base(self) -> Optional[float]:
        return parse_strict_numeric(self.TaxBase)

    @property
    def parsed_total_amount(self) -> Optional[float]:
        return parse_strict_numeric(self.TotalAmountWithVAT)

    @property
    def parsed_ocr_accuracy(self) -> Optional[float]:
        return parse_strict_numeric(self.OCRAccuracy)
