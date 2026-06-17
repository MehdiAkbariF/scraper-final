"""
Product data model for Torob and Digikala.
"""

from typing import Dict, List, Optional, Any


class Product:
    """
    Product data model.
    """
    
    def __init__(self):
        self.url: str = ""
        self.product_id: str = ""
        self.title: str = ""
        self.brand: str = ""
        self.specifications: Dict[str, str] = {}
        self.description: str = ""
        self.short_description: str = ""
        self.main_image: str = ""
        self.images: List[str] = []
        self.price: Dict[str, Any] = {}
        self.breadcrumb: List[Dict[str, str]] = []
        self.compatible_cars: List[str] = []
        self.seo: Dict[str, str] = {}
        # Content sections
        self.introduction: str = ""
        self.expert_review: str = ""
        self.summary: str = ""
        self.content_sections: Dict[str, str] = {}
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        result = {
            "url": self.url,
            "product_id": self.product_id,
            "title": self.title,
            "brand": self.brand,
            "specifications": self.specifications,
            "images": {
                "main": self.main_image,
                "all": self.images
            },
            "price": self.price,
            "breadcrumb": self.breadcrumb,
            "compatible_cars": self.compatible_cars
        }
        
        if self.description:
            result["description"] = self.description
        if self.short_description:
            result["short_description"] = self.short_description
        if self.seo:
            result["seo"] = self.seo
        if self.introduction:
            result["introduction"] = self.introduction
        if self.expert_review:
            result["expert_review"] = self.expert_review
        if self.summary:
            result["summary"] = self.summary
        if self.content_sections:
            result["content_sections"] = self.content_sections
        
        return result
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        import json
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)