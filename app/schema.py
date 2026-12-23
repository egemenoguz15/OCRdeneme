"""The answer expected from the model. Numbers travel as text, such as "1234.56"."""

from decimal import Decimal, InvalidOperation
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

UNKNOWN = {"Bilinmiyor", "Okunamıyor", ""}


def _number_or_unknown(text: str) -> str:
    if text in UNKNOWN:
        return "Bilinmiyor"
    try:
        if Decimal(text).is_finite():
            return text
    except InvalidOperation:
        pass
    raise ValueError(f"not a plain number: {text!r}")


Number = Annotated[str, AfterValidator(_number_or_unknown)]
Score = Annotated[int, Field(ge=0, le=100)]


class Answer(BaseModel):
    model_config = ConfigDict(coerce_numbers_to_str=True)


class Item(Answer):
    ItemIndex: int
    ProductName: str
    VATCost: Number
    VATPercentage: Number
    AmountWithVAT_TL: Number


class FieldConfidence(Answer):
    TotalAmountWithVAT: Score
    TaxBase: Score
    AverageVATPercentage: Score
    ReceiptDate: Score
    Currency: Score


class Receipt(Answer):
    expenseIsValid: bool
    ExpenseDocumentType: str
    CompanyName: str
    ReceiptDate: str
    Currency: str
    TaxBase: Number
    TotalAmountWithVAT: Number
    AverageVATPercentage: Number
    ExpenseType: str
    ClosestExpenseTypeName: str
    Items: list[Item]
    OCRAccuracy: Number
    FieldConfidence: FieldConfidence

    def fields_to_check(self, minimum: int) -> list[str]:
        return [name for name, score in self.FieldConfidence if score < minimum]
