# Copyright 2026 Aros Team
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Email structure domain models."""

from .base import EmailStructure
from .button import Button
from .callout import Callout
from .card import Card
from .chart import Chart, ChartItem
from .code import Code
from .column_cell import ColumnCell
from .columns import Columns
from .divider import Divider
from .footnotes import Footnote, Footnotes
from .heading import Heading
from .image import Image
from .inline_ref import InlineRef
from .kpis import KpiItem, Kpis
from .link import Link
from .list import List
from .math import MathBlock
from .paragraph import Paragraph
from .quote import Quote
from .rating import Rating
from .spacer import Spacer
from .sparkline import Sparkline
from .steps import StepItem, Steps
from .table import Table

__all__ = [
    "EmailStructure",
    "Button",
    "Callout",
    "Card",
    "Chart",
    "ChartItem",
    "Code",
    "ColumnCell",
    "Columns",
    "Divider",
    "Footnote",
    "Footnotes",
    "Heading",
    "Image",
    "InlineRef",
    "KpiItem",
    "Kpis",
    "Link",
    "List",
    "MathBlock",
    "Paragraph",
    "Quote",
    "Rating",
    "Spacer",
    "Sparkline",
    "StepItem",
    "Steps",
    "Table",
]
