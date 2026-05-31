"""
EDI file parser supporting X12 (ANSI ASC X12) and EDIFACT formats.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from typing import Optional


# ── X12 segment / element descriptions ────────────────────────────────────────

X12_SEGMENTS: dict[str, dict] = {
    "ISA": {
        "name": "Interchange Control Header",
        "elements": [
            "Authorization Information Qualifier",
            "Authorization Information",
            "Security Information Qualifier",
            "Security Information",
            "Interchange ID Qualifier (Sender)",
            "Interchange Sender ID",
            "Interchange ID Qualifier (Receiver)",
            "Interchange Receiver ID",
            "Interchange Date",
            "Interchange Time",
            "Repetition Separator",
            "Interchange Control Version Number",
            "Interchange Control Number",
            "Acknowledgment Requested",
            "Interchange Usage Indicator",
            "Component Element Separator",
        ],
    },
    "GS": {
        "name": "Functional Group Header",
        "elements": [
            "Functional Identifier Code",
            "Application Sender's Code",
            "Application Receiver's Code",
            "Date",
            "Time",
            "Group Control Number",
            "Responsible Agency Code",
            "Version / Release / Industry Identifier Code",
        ],
    },
    "ST": {
        "name": "Transaction Set Header",
        "elements": ["Transaction Set Identifier Code", "Transaction Set Control Number"],
    },
    "SE": {
        "name": "Transaction Set Trailer",
        "elements": ["Number of Included Segments", "Transaction Set Control Number"],
    },
    "GE": {
        "name": "Functional Group Trailer",
        "elements": ["Number of Transaction Sets Included", "Group Control Number"],
    },
    "IEA": {
        "name": "Interchange Control Trailer",
        "elements": ["Number of Included Functional Groups", "Interchange Control Number"],
    },
    "BEG": {
        "name": "Beginning Segment for Purchase Order",
        "elements": [
            "Transaction Set Purpose Code",
            "Purchase Order Type Code",
            "Purchase Order Number",
            "Release Number",
            "Date",
            "Contract Number",
            "Acknowledgment Type",
        ],
    },
    "BIG": {
        "name": "Beginning Segment for Invoice",
        "elements": [
            "Date",
            "Invoice Number",
            "Date (PO Date)",
            "Purchase Order Number",
            "Release Number",
            "Change Order Sequence Number",
            "Transaction Type Code",
        ],
    },
    "N1": {
        "name": "Name",
        "elements": [
            "Entity Identifier Code",
            "Name",
            "Identification Code Qualifier",
            "Identification Code",
            "EDI Implementation Standard",
            "Code List Qualifier Code",
        ],
    },
    "N2": {
        "name": "Additional Name Information",
        "elements": ["Name", "Name (2)"],
    },
    "N3": {
        "name": "Address Information",
        "elements": ["Address Information", "Address Information (2)"],
    },
    "N4": {
        "name": "Geographic Location",
        "elements": [
            "City Name",
            "State or Province Code",
            "Postal Code",
            "Country Code",
            "Location Qualifier",
            "Location Identifier",
        ],
    },
    "PO1": {
        "name": "Baseline Item Data (Purchase Order)",
        "elements": [
            "Assigned Identification",
            "Quantity Ordered",
            "Unit or Basis for Measurement Code",
            "Unit Price",
            "Basis of Unit Price Code",
            "Product/Service ID Qualifier",
            "Product/Service ID",
            "Product/Service ID Qualifier (2)",
            "Product/Service ID (2)",
        ],
    },
    "IT1": {
        "name": "Baseline Item Data (Invoice)",
        "elements": [
            "Assigned Identification",
            "Quantity Invoiced",
            "Unit or Basis for Measurement Code",
            "Unit Price",
            "Basis of Unit Price Code",
            "Product/Service ID Qualifier",
            "Product/Service ID",
        ],
    },
    "TDS": {
        "name": "Total Monetary Value Summary",
        "elements": ["Amount"],
    },
    "TXI": {
        "name": "Tax Information",
        "elements": [
            "Tax Type Code",
            "Monetary Amount",
            "Percent",
            "Tax Jurisdiction Code Qualifier",
            "Tax Jurisdiction Code",
            "Tax Exempt Code",
            "Relationship Code",
            "Dollars per Unit",
            "Percent Qualifier",
            "Tax Category Code",
            "Flat Tax Amount",
            "Tax Identification Number",
        ],
    },
    "CTT": {
        "name": "Transaction Totals",
        "elements": [
            "Number of Line Items",
            "Hash Total",
            "Weight",
            "Unit or Basis for Measurement Code",
            "Volume",
            "Unit or Basis for Measurement Code (2)",
            "Description",
        ],
    },
    "AMT": {
        "name": "Monetary Amount",
        "elements": ["Amount Qualifier Code", "Monetary Amount", "Credit/Debit Flag Code"],
    },
    "REF": {
        "name": "Reference Identification",
        "elements": [
            "Reference Identification Qualifier",
            "Reference Identification",
            "Description",
        ],
    },
    "DTM": {
        "name": "Date/Time Reference",
        "elements": [
            "Date/Time Qualifier",
            "Date",
            "Time",
            "Time Code",
            "Date Time Period Format Qualifier",
            "Date Time Period",
        ],
    },
    "PID": {
        "name": "Product/Item Description",
        "elements": [
            "Item Description Type",
            "Product/Process Characteristic Code",
            "Agency Qualifier Code",
            "Product Description Code",
            "Description",
            "Surface/Layer/Position Code",
            "Source Subqualifier",
            "Yes/No Condition or Response Code",
            "Language Code",
        ],
    },
    "SAC": {
        "name": "Service, Promotion, Allowance, or Charge Information",
        "elements": [
            "Allowance or Charge Indicator",
            "Service, Promotion, Allowance, or Charge Code",
            "Agency Qualifier Code",
            "Agency Service, Promotion, Allowance, or Charge Code",
            "Amount",
            "Allowance/Charge Percent Qualifier",
            "Percent",
            "Rate",
            "Unit or Basis for Measurement Code",
            "Quantity",
            "Intermediate Network Carrier",
            "Description",
            "Language Code",
        ],
    },
    "HL": {
        "name": "Hierarchical Level",
        "elements": [
            "Hierarchical ID Number",
            "Hierarchical Parent ID Number",
            "Hierarchical Level Code",
            "Hierarchical Child Code",
        ],
    },
    "PRF": {
        "name": "Purchase Order Reference",
        "elements": [
            "Purchase Order Number",
            "Release Number",
            "Change Order Sequence Number",
            "Date",
        ],
    },
    "TD1": {
        "name": "Carrier Details (Quantity and Weight)",
        "elements": [
            "Packaging Code",
            "Lading Quantity",
            "Commodity Code",
            "Lading Description",
            "Weight Qualifier",
            "Weight",
            "Unit or Basis for Measurement Code",
            "Volume",
            "Unit or Basis for Measurement Code (2)",
        ],
    },
    "TD5": {
        "name": "Carrier Details (Routing Sequence/Transit Time)",
        "elements": [
            "Routing Sequence Code",
            "Identification Code Qualifier",
            "Identification Code",
            "Transportation Method/Type Code",
            "Routing",
            "Shipment/Order Status Code",
            "Reference Identification Qualifier",
            "Reference Identification",
            "Service Level Code",
        ],
    },
    "MAN": {
        "name": "Marks and Numbers",
        "elements": [
            "Marks and Numbers Qualifier",
            "Marks and Numbers",
            "Marks and Numbers (2)",
            "Marks and Numbers Qualifier (2)",
        ],
    },
    "SHP": {
        "name": "Shipped/Ordered Information",
        "elements": [
            "Quantity Differences Code",
            "Quantity",
            "Unit or Basis for Measurement Code",
            "Quantity (2)",
            "Unit or Basis for Measurement Code (2)",
        ],
    },
    "CUR": {
        "name": "Currency",
        "elements": [
            "Entity Identifier Code",
            "Currency Code",
            "Exchange Rate",
            "Entity Identifier Code (2)",
            "Currency Code (2)",
        ],
    },
    "FOB": {
        "name": "F.O.B. Related Instructions",
        "elements": [
            "Shipment Method of Payment",
            "Location Qualifier",
            "Description",
            "Transportation Terms Qualifier Code",
            "Transportation Terms Code",
            "Location Qualifier (2)",
            "Description (2)",
        ],
    },
    "SCH": {
        "name": "Line Item Schedule",
        "elements": [
            "Quantity",
            "Unit or Basis for Measurement Code",
            "Entity Identifier Code",
            "Name",
            "Date/Time Qualifier",
            "Date",
            "Date/Time Qualifier (2)",
            "Date (2)",
        ],
    },
    "MSG": {
        "name": "Message Text",
        "elements": ["Free-Form Message Text", "Printer Carriage Control Code", "Number"],
    },
    "NTE": {
        "name": "Note/Special Instruction",
        "elements": ["Note Reference Code", "Description"],
    },
    "QTY": {
        "name": "Quantity",
        "elements": [
            "Quantity Qualifier",
            "Quantity",
            "Unit or Basis for Measurement Code",
            "Free-Form Information",
        ],
    },
    "SN1": {
        "name": "Item Detail (Shipment)",
        "elements": [
            "Assigned Identification",
            "Number of Units Shipped",
            "Unit or Basis for Measurement Code",
            "Quantity Shipped—Original",
            "Unit or Basis for Measurement Code (2)",
            "Ship/Delivery or Calendar Pattern Code",
            "Ship/Delivery Pattern Time Code",
        ],
    },
    "W06": {
        "name": "Warehouse Shipment Identification",
        "elements": [
            "Reporting Code",
            "Depot Number",
            "Date",
            "Shipment Identification Number",
            "Agent Shipment ID Number",
            "Purchase Order Number",
            "Master Reference/Link Number",
            "Shipment Method of Payment",
        ],
    },
}

X12_TRANSACTION_SETS: dict[str, str] = {
    "100": "Insurance Plan Description",
    "101": "Name and Address Lists",
    "102": "Associated Data",
    "103": "Abandoned Property Filings",
    "104": "Air Shipment Information",
    "105": "Business Entity Filings",
    "106": "Motor Carrier Rate Branch",
    "107": "Request for Motor Carrier Rate Amendment",
    "108": "Response to a Motor Carrier Rate Amendment",
    "109": "Vessel Content Details",
    "110": "Air Freight Details and Invoice",
    "112": "Property Damage Report",
    "113": "Election Campaign and Lobbyist Reporting",
    "120": "Vehicle Shipping Order",
    "121": "Vehicle Service",
    "124": "Vehicle Damage",
    "125": "Multilevel Railcar Load Details",
    "126": "Vehicle Application Advice",
    "127": "Vehicle Baying Order",
    "128": "Dealer Information",
    "129": "Vehicle Carrier Rate Update",
    "130": "Student Educational Record (Transcript)",
    "131": "Student Educational Record (Transcript) Acknowledgment",
    "135": "Student Loan Application",
    "138": "Student Loan Guarantee Result",
    "139": "Student Loan Transfer and Status Verification",
    "140": "Product Registration",
    "141": "Product Service Claim Response",
    "142": "Product Service Claim",
    "143": "Product Service Notification",
    "144": "Student Loan Transfer Acknowledgment",
    "146": "Request for Student Educational Deferment",
    "147": "Response to Request for Deferment",
    "148": "Report of Injury, Illness or Incident",
    "149": "Notice of Tax Adjustment or Assessment",
    "150": "Tax Rate Notification",
    "151": "Electronic Filing of Tax Return Data Acknowledgment",
    "152": "Statistical Government Information",
    "153": "Unemployment Insurance Tax Claim or Charge Information",
    "154": "Secured Interest Filing",
    "155": "Business Credit Report",
    "157": "Notice of Power of Attorney",
    "158": "Tax Jurisdiction Sourcing",
    "159": "Motion Picture Booking Confirmation",
    "160": "Transportation Automatic Equipment Identification",
    "161": "Train Sheet",
    "163": "Transportation Appointment Schedule Information",
    "170": "Revenue Receipts Statement",
    "175": "Court and Law Enforcement Notice",
    "176": "Court Submission",
    "179": "Environmental Compliance Reporting",
    "180": "Return Merchandise Authorization and Notification",
    "185": "Royalty Regulatory Report",
    "186": "Insurance Underwriting Requirements Reporting",
    "187": "Premium Audit Request and Return",
    "188": "Educational Course Inventory",
    "189": "Application for Admission to Educational Institutions",
    "190": "Student Enrollment Verification",
    "191": "Student Loan Pre-Claims and Claims",
    "194": "Grant or Assistance Application",
    "195": "Federal Communications Commission (FCC) License Application",
    "196": "Contractor Cost Data Reporting",
    "197": "Real Estate Title Insurance Services Order",
    "198": "Loan Verification Information",
    "199": "Real Estate Closing Information",
    "200": "Mortgage Credit Report",
    "201": "Residential Loan Application",
    "202": "Secondary Mortgage Market Loan Delivery",
    "203": "Secondary Mortgage Market Investor Report",
    "204": "Motor Carrier Load Tender",
    "205": "Mortgage Note",
    "206": "Real Estate Inspection",
    "210": "Motor Carrier Freight Details and Invoice",
    "211": "Motor Carrier Bill of Lading",
    "212": "Motor Carrier Delivery Trailer Manifest",
    "213": "Motor Carrier Shipment Status Inquiry",
    "214": "Transportation Carrier Shipment Status Message",
    "215": "Motor Carrier Pickup Manifest",
    "216": "Motor Carrier Shipment Pickup Notification",
    "217": "Motor Carrier Loading and Route Guide",
    "219": "Logistics Service Request",
    "220": "Logistics Service Response",
    "222": "Cartage Work Assignment",
    "223": "Consolidators Freight Bill and Invoice",
    "224": "Motor Carrier Summary Freight Bill Manifest",
    "225": "Response to a Cartage Work Assignment",
    "227": "Trailer Usage Report",
    "228": "Equipment Inspection Report",
    "240": "Motor Carrier Package Status",
    "242": "Data Status Tracking",
    "244": "Product Source Information",
    "245": "Real Estate Tax Service Response",
    "248": "Account Assignment/Inquiry and Service/Status",
    "249": "Animal Toxicological Data",
    "250": "Purchase Order Shipment Management Document",
    "251": "Pricing Support",
    "252": "Insurance Producer Administration",
    "255": "Purchasing Reference File Overlay",
    "256": "Periodic Compensation",
    "260": "Application for Mortgage Insurance Benefits",
    "261": "Real Estate Information Request",
    "262": "Real Estate Information Report",
    "263": "Residential Mortgage Insurance Explanation of Benefits",
    "264": "Mortgage Loan Default Status",
    "265": "Real Estate Title Evidence",
    "266": "Mortgage or Property Record Change Notification",
    "267": "Individual Life, Annuity and Disability Application",
    "268": "Annuity Activity",
    "269": "Health Benefits Enrollment",
    "270": "Eligibility, Coverage or Benefit Inquiry",
    "271": "Eligibility, Coverage or Benefit Information",
    "272": "Property and Casualty Loss Notification",
    "273": "Insurance/Annuity Application Status",
    "274": "Healthcare Provider Information",
    "275": "Patient Information",
    "276": "Health Care Claim Status Request",
    "277": "Health Care Information Status Notification",
    "278": "Health Care Services Review Information",
    "280": "Voter Registration Information",
    "283": "Tax or Revenue Clearance",
    "284": "Commercial Vehicle Safety and Credentials Information Exchange",
    "285": "Commercial Vehicle Safety Reports",
    "286": "Commercial Vehicle Credentials",
    "288": "Wage Determination",
    "290": "Cooperative Advertising Agreements",
    "300": "Reservation (Booking Request) (Ocean)",
    "301": "Confirmation (Ocean)",
    "303": "Booking Cancellation (Ocean)",
    "304": "Shipping Instructions",
    "309": "U.S. Customs Manifest",
    "310": "Freight Receipt and Invoice (Ocean)",
    "311": "Canada Customs Information",
    "312": "Arrival Notice (Ocean)",
    "313": "Shipment Status Inquiry (Ocean)",
    "315": "Status Details (Ocean)",
    "317": "Delivery/Pickup Order",
    "319": "Terminal Information",
    "322": "Terminal Operations and Intermodal Ramp Activity",
    "323": "Vessel Schedule and Itinerary (Ocean)",
    "324": "Vessel Stow Plan (Ocean)",
    "325": "Consolidation of Goods in Container",
    "326": "Consignment Summary List",
    "350": "U.S. Customs Release Information",
    "352": "U.S. Customs Carrier General Order Status",
    "353": "U.S. Customs Events Advisory Details",
    "354": "U.S. Customs Automated Manifest Archive Status",
    "355": "U.S. Customs Acceptance/Rejection",
    "356": "U.S. Customs Permit to Transfer Request",
    "357": "U.S. Customs In-Bond Information",
    "358": "U.S. Customs Consist Information",
    "361": "Carrier Interchange Agreement (Ocean)",
    "362": "Cargo Insurance Advice of Shipment",
    "404": "Rail Carrier Shipment Information",
    "410": "Rail Carrier Freight Details and Invoice",
    "412": "Trailer or Container Repair Billing",
    "414": "Rail Carhire Settlements",
    "417": "Rail Carrier Waybill Interchange",
    "418": "Rail Advance Interchange Consist",
    "419": "Advance Car Disposition",
    "420": "Car Handling Information",
    "421": "Estimated Time of Arrival and Car Scheduling",
    "422": "Shipper's Car Order",
    "423": "Rail Industrial Switch List",
    "425": "Rail Waybill Request",
    "426": "Rail Revenue Waybill",
    "429": "Railroad Retirement Activity",
    "431": "Railroad Station Master File",
    "432": "Rail Deprescription",
    "433": "Railroad Unemployment Activity",
    "434": "Railroad Retirement Activity",
    "435": "Standard Transportation Commodity Code Master",
    "436": "Locomotive Information",
    "437": "Railroad Junctions and Interchanges Activity",
    "440": "Shipment Weights",
    "451": "Railroad Event Report",
    "452": "Railroad Problem Log Inquiry or Advice",
    "453": "Railroad Service Commitment Advice",
    "455": "Railroad Parameter Trace Registration",
    "456": "Railroad Equipment Inquiry or Advice",
    "460": "Railroad Price Distribution Request or Response",
    "463": "Rail Rate Reply",
    "466": "Rate Request",
    "468": "Rate Docket Journal Log",
    "470": "Railroad Clearance",
    "475": "Rail Route File Maintenance",
    "485": "Ratemaking Action",
    "486": "Rate Docket Expiration",
    "490": "Rate Group Definition",
    "492": "Miscellaneous Rates",
    "494": "Rail Scale Rates",
    "500": "Medical Event Reporting",
    "501": "Vendor Performance Review",
    "503": "Pricing History",
    "504": "Clauses and Provisions",
    "511": "Requisition",
    "517": "Material Obligation Validation",
    "521": "Income or Asset Offset",
    "527": "Material Due-In and Receipt",
    "536": "Logistics Reassignment",
    "540": "Notice of Employment Status",
    "561": "Contract Abstract",
    "567": "Contract Completion Status",
    "568": "Contract Payment Management Report",
    "601": "U.S. Customs Export Shipment Information",
    "602": "Transportation Services Tender",
    "620": "Excavation Communication",
    "625": "Well Information",
    "650": "Maintenance Service Order",
    "715": "Intermodal Group Loading Plan",
    "753": "Request for Routing Instructions",
    "754": "Routing Instructions",
    "805": "Contract Pricing Proposal",
    "806": "Project Schedule Reporting",
    "810": "Invoice",
    "811": "Consolidated Service Invoice/Statement",
    "812": "Credit/Debit Adjustment",
    "813": "Electronic Filing of Tax Return Data",
    "814": "General Request, Response or Confirmation",
    "815": "Cryptographic Service Message",
    "816": "Organizational Relationships",
    "818": "Commission Sales Report",
    "819": "Operating Expense Statement",
    "820": "Payment Order/Remittance Advice",
    "821": "Financial Information Reporting",
    "822": "Account Analysis",
    "823": "Lockbox",
    "824": "Application Advice",
    "825": "Tax Filing Acknowledgment",
    "826": "Tax Information Exchange",
    "827": "Financial Return Notice",
    "828": "Debit Authorization",
    "829": "Payment Cancellation Request",
    "830": "Planning Schedule with Release Capability",
    "831": "Application Control Totals",
    "832": "Price/Sales Catalog",
    "833": "Mortgage Credit Report Order",
    "834": "Benefit Enrollment and Maintenance",
    "835": "Health Care Claim Payment/Advice",
    "836": "Procurement Notices",
    "837": "Health Care Claim",
    "838": "Trading Partner Profile",
    "839": "Project Cost Reporting",
    "840": "Request for Quotation",
    "841": "Specifications/Technical Information",
    "842": "Nonconformance Report",
    "843": "Response to Request for Quotation",
    "844": "Product Transfer Account Adjustment",
    "845": "Price Authorization Acknowledgment/Status",
    "846": "Inventory Inquiry/Advice",
    "847": "Material Claim",
    "848": "Material Safety Data Sheet",
    "849": "Response to Product Transfer Account Adjustment",
    "850": "Purchase Order",
    "851": "Asset Schedule",
    "852": "Product Activity Data",
    "853": "Routing and Carrier Instruction",
    "854": "Shipment Delivery Discrepancy Information",
    "855": "Purchase Order Acknowledgment",
    "856": "Ship Notice/Manifest",
    "857": "Shipment and Billing Notice",
    "858": "Shipment Information",
    "859": "Freight Invoice",
    "860": "Purchase Order Change Request—Buyer Initiated",
    "861": "Receiving Advice/Acceptance Certificate",
    "862": "Shipping Schedule",
    "863": "Report of Test Results",
    "864": "Text Message",
    "865": "Purchase Order Change Acknowledgment/Request—Seller Initiated",
    "866": "Production Sequence",
    "867": "Product Transfer and Resale Report",
    "868": "Electronic Form Structure",
    "869": "Order Status Inquiry",
    "870": "Order Status Report",
    "871": "Component Parts Content",
    "872": "Residential Mortgage Insurance Application",
    "873": "Commodity Movement Services",
    "874": "Commodity Movement Services Response",
    "875": "Grocery Products Purchase Order",
    "876": "Grocery Products Purchase Order Change",
    "877": "Manufacturer Coupon Family Code Structure",
    "878": "Product Authorization/De-authorization",
    "879": "Price Change",
    "880": "Grocery Products Invoice",
    "881": "Manufacturer Coupon Redemption Detail",
    "882": "Direct Store Delivery Summary Information",
    "883": "Market Development Fund Allocation",
    "884": "Market Development Fund Settlement",
    "885": "Retail Account Characteristics",
    "886": "Customer Call Reporting",
    "887": "Coupon Notification",
    "888": "Item Maintenance",
    "889": "Promotion Announcement",
    "890": "Contract & Rebate Management Transaction",
    "891": "Deduction Research Report",
    "893": "Item Information Request",
    "894": "Delivery/Return Base Record",
    "895": "Delivery/Return Acknowledgment or Adjustment",
    "896": "Product Dimension Maintenance",
    "897": "Data Synchronization",
    "920": "Loss or Damage Claim—General Commodities",
    "924": "Loss or Damage Claim—Motor Vehicle",
    "925": "Claim Tracer",
    "926": "Claim Status Report and Tracer Reply",
    "928": "Automotive Inspection Detail",
    "940": "Warehouse Shipping Order",
    "943": "Warehouse Stock Transfer Shipment Advice",
    "944": "Warehouse Stock Transfer Receipt Advice",
    "945": "Warehouse Shipping Advice",
    "947": "Warehouse Inventory Adjustment Advice",
    "980": "Functional Group Totals",
    "990": "Response to a Load Tender",
    "993": "Secured Receipt or Acknowledgment",
    "994": "Administrative Message",
    "996": "File Transfer",
    "997": "Functional Acknowledgment",
    "998": "Set Cancellation",
    "999": "Implementation Acknowledgment",
}

X12_ENTITY_CODES: dict[str, str] = {
    "BT": "Bill-to Party",
    "BY": "Buying Party",
    "CN": "Consignee",
    "CO": "Corporate",
    "EN": "End User",
    "FD": "Freight Destination",
    "FR": "Freight Forwarder",
    "II": "Issuer of Invoice",
    "MI": "Message Issuer",
    "PR": "Purchase Order Recipient",
    "SE": "Selling Party",
    "SF": "Ship From",
    "ST": "Ship To",
    "SU": "Supplier",
    "VN": "Vendor",
    "WH": "Warehouse",
}

# ── EDIFACT segment descriptions ───────────────────────────────────────────────

EDIFACT_SEGMENTS: dict[str, dict] = {
    "UNA": {
        "name": "Service String Advice",
        "description": "Defines the special characters used as delimiters",
    },
    "UNB": {
        "name": "Interchange Header",
        "elements": [
            "Syntax Identifier",
            "Interchange Sender Identification",
            "Interchange Recipient Identification",
            "Date/Time of Preparation",
            "Interchange Control Reference",
            "Recipient Reference/Password Details",
            "Application Reference",
            "Processing Priority Code",
            "Acknowledgement Request",
            "Interchange Agreement Identifier",
            "Test Indicator",
        ],
    },
    "UNH": {
        "name": "Message Header",
        "elements": [
            "Message Reference Number",
            "Message Identifier",
        ],
    },
    "UNT": {
        "name": "Message Trailer",
        "elements": ["Number of Segments in a Message", "Message Reference Number"],
    },
    "UNG": {
        "name": "Functional Group Header",
        "elements": [
            "Functional Group Identification",
            "Application Sender's Identification",
            "Application Recipient's Identification",
            "Date/Time of Preparation",
            "Functional Group Reference Number",
            "Controlling Agency",
            "Message Version",
        ],
    },
    "UNE": {
        "name": "Functional Group Trailer",
        "elements": ["Number of Messages", "Functional Group Reference Number"],
    },
    "UNZ": {
        "name": "Interchange Trailer",
        "elements": ["Interchange Control Count", "Interchange Control Reference"],
    },
    "BGM": {
        "name": "Beginning of Message",
        "elements": [
            "Document/Message Name",
            "Document/Message Number",
            "Message Function Code",
            "Response Type Code",
        ],
    },
    "DTM": {
        "name": "Date/Time/Period",
        "elements": ["Date/Time/Period Details"],
    },
    "NAD": {
        "name": "Name and Address",
        "elements": [
            "Party Function Code Qualifier",
            "Party Identification Details",
            "Name and Address",
            "Party Name",
            "Street",
            "City Name",
            "Country Sub-Entity Identification",
            "Postcode Identification",
            "Country, Coded",
        ],
    },
    "LIN": {
        "name": "Line Item",
        "elements": [
            "Line Item Number",
            "Action Request/Notification",
            "Item Number Details",
            "Sub-Line Indicator",
            "Configuration Level Number",
            "Configuration Operator",
        ],
    },
    "QTY": {
        "name": "Quantity",
        "elements": ["Quantity Details"],
    },
    "PRI": {
        "name": "Price Details",
        "elements": ["Price Information"],
    },
    "MOA": {
        "name": "Monetary Amount",
        "elements": ["Monetary Amount"],
    },
    "TAX": {
        "name": "Duty/Tax/Fee Details",
        "elements": [
            "Duty/Tax/Fee Function Code Qualifier",
            "Duty/Tax/Fee Type Details",
            "Duty/Tax/Fee Account Detail",
            "Duty/Tax/Fee Rate Details",
            "Party Tax Identification Number",
        ],
    },
    "ALC": {
        "name": "Allowance or Charge",
        "elements": [
            "Allowance or Charge Qualifier",
            "Allowance/Charge Information",
            "Settlement Means Code",
            "Calculation Sequence Code",
            "Special Services Identification",
        ],
    },
    "RFF": {
        "name": "Reference",
        "elements": ["Reference"],
    },
    "CUX": {
        "name": "Currencies",
        "elements": [
            "Currency Details (Usage)",
            "Currency Details (Reference)",
            "Rate of Exchange",
            "Currency Market Exchange",
        ],
    },
    "PAT": {
        "name": "Payment Terms Basis",
        "elements": [
            "Payment Terms Type Code Qualifier",
            "Payment Terms",
            "Payment Terms",
            "Terms Time Information",
        ],
    },
    "TOD": {
        "name": "Terms of Delivery or Transport",
        "elements": [
            "Delivery or Transport Terms Function Code",
            "Transport Charges Method of Payment Code",
            "Terms of Delivery or Transport",
        ],
    },
    "TDT": {
        "name": "Details of Transport",
        "elements": [
            "Transport Stage Code Qualifier",
            "Means of Transport Journey Identification",
            "Mode of Transport",
            "Means of Transport",
            "Carrier",
            "Transit Direction Indicator Code",
            "Excess Transportation Information",
            "Transport Identification",
            "Transport Ownership",
        ],
    },
    "LOC": {
        "name": "Place/Location Identification",
        "elements": [
            "Location Function Code Qualifier",
            "Location Identification",
            "Related Location One Identification",
            "Related Location Two Identification",
            "Relation Code",
        ],
    },
    "MEA": {
        "name": "Measurements",
        "elements": [
            "Measurement Application Qualifier",
            "Measurement Details",
            "Value Range",
        ],
    },
    "PAC": {
        "name": "Package",
        "elements": [
            "Package Number",
            "Packaging Details",
            "Package Type",
            "Package Type Description",
            "Returnable Package Details",
        ],
    },
    "PIA": {
        "name": "Additional Product ID",
        "elements": [
            "Product Identifier Code Qualifier",
            "Item Number",
            "Item Number (2)",
            "Item Number (3)",
            "Item Number (4)",
            "Item Number (5)",
        ],
    },
    "IMD": {
        "name": "Item Description",
        "elements": [
            "Item Description Type Code",
            "Item Characteristic Code",
            "Item Description",
        ],
    },
    "FTX": {
        "name": "Free Text",
        "elements": [
            "Text Subject Code Qualifier",
            "Text Function Code",
            "Text Reference",
            "Text Literal",
            "Language Name Code",
        ],
    },
    "SCC": {
        "name": "Scheduling Conditions",
        "elements": [
            "Delivery Plan Commitment Level Code",
            "Delivery Instructions Code",
            "Pattern Description",
        ],
    },
    "CNT": {
        "name": "Control Total",
        "elements": ["Control"],
    },
    "UNS": {
        "name": "Section Control",
        "elements": ["Section Identification"],
    },
    "GIS": {
        "name": "General Indicator",
        "elements": ["Processing Indicator Details"],
    },
    "CTA": {
        "name": "Contact Information",
        "elements": ["Contact Function Code", "Department or Employee Details"],
    },
    "COM": {
        "name": "Communication Contact",
        "elements": ["Communication Contact"],
    },
}

EDIFACT_MESSAGE_TYPES: dict[str, str] = {
    "APERAK": "Application Error and Acknowledgement Message",
    "AUTHOR": "Authorization Message",
    "BANSTA": "Banking Status Message",
    "BAPLIE": "Bayplan/Stowage Plan Occupied and Empty Locations Message",
    "BERMAN": "Berth Management Message",
    "BMISRM": "Bulk Marine Inspection Summary Report Message",
    "BOPBNK": "Bank Transactions and Portfolio Transactions Report Message",
    "BOPCUS": "Balance of Payment Customer Transaction Report Message",
    "BOPDIR": "Direct Balance of Payment Declaration Message",
    "BOPINF": "Balance of Payment Information from Customer Message",
    "CALINF": "Vessel Call Information Message",
    "CASINT": "Request for Legal Administration Action in Civil Proceedings Message",
    "CASRES": "Legal Administration Response in Civil Proceedings Message",
    "CHACCO": "Chart of Accounts Message",
    "CLASET": "Classification Information Set Message",
    "CNTCND": "Contractual Conditions Message",
    "COACSU": "Commercial Account Summary Message",
    "COARRI": "Container Discharge/Loading Report Message",
    "CODECO": "Container Gate-In/Gate-Out Report Message",
    "CODENO": "Permit Expiration/Clearance Ready Notice Message",
    "COEDOR": "Container Stock Report Message",
    "COHAOR": "Container Stuffing/Stripping Order Message",
    "COLREQ": "Request for a Color Palette Message",
    "COMDIS": "Commercial Dispute Message",
    "CONAPW": "Advice on Pending Works Message",
    "CONDPV": "Direct Payment Valuation Message",
    "CONDRA": "Drawing Administration Message",
    "CONDRO": "Ordering of Drawing Message",
    "CONEST": "Establishment of Contract Message",
    "CONITT": "Invitation to Tender Message",
    "CONPVA": "Payment Valuation Message",
    "CONQVA": "Quantity Valuation Message",
    "CONRPW": "Response of Pending Works Message",
    "CONTEN": "Tender Message",
    "CONTRL": "Interchange Control Structure (Acknowledgment)",
    "CONWQD": "Work Item Quantity Determination Message",
    "COPARN": "Consignment Pre-Advice Notification Message",
    "COPINO": "Container Pre-Inspection Order Message",
    "COPRAR": "Container Discharge/Loading Order Message",
    "COREOR": "Container Release Order Message",
    "COSTCO": "Container Stuffing/Stripping Confirmation Message",
    "COSTOR": "Container Stuffing/Stripping Order Message",
    "CREADV": "Credit Advice Message",
    "CREEXT": "Extended Credit Advice Message",
    "CREMUL": "Multiple Credit Advice Message",
    "CUSDEC": "Customs Declaration Message",
    "CUSEXP": "Customs Express Consignment Declaration Message",
    "CUSPED": "Customs Permit to Deviate Message",
    "CUSPRE": "Customs Pre-shipment Information Message",
    "CUSREC": "Customs Cargo Report Message",
    "CUSRES": "Customs Response Message",
    "DEBADV": "Debit Advice Message",
    "DEBEXT": "Extended Debit Advice Message",
    "DEBMUL": "Multiple Debit Advice Message",
    "DELFOR": "Delivery Schedule Message",
    "DELJIT": "Delivery Just In Time Message",
    "DESADV": "Despatch Advice Message",
    "DESTIM": "Equipment Damage and Repair Estimate Message",
    "DIRDEB": "Direct Debit Message",
    "DIRDEF": "Directory Definition Message",
    "DMRDEF": "Data Maintenance Request Definition Message",
    "DMSTAT": "Data Maintenance Status and Error Report Message",
    "DOCADV": "Documentary Credit Advice Message",
    "DOCAMA": "Advice of an Amendment of a Documentary Credit Message",
    "DOCAMI": "Documentary Credit Amendment Information Message",
    "DOCAMR": "Request for an Amendment of a Documentary Credit Message",
    "DOCAPP": "Documentary Credit Application Message",
    "DOCARE": "Response to an Amendment of a Documentary Credit Message",
    "DOCINF": "Documentary Credit Issuance Information Message",
    "ENTREC": "Accounting Entries Message",
    "FINCAN": "Financial Cancellation Message",
    "FINPAY": "Multiple Interbank Funds Transfer Message",
    "FINSTA": "Financial Statement of an Account Message",
    "GENRAL": "General Purpose Message",
    "GESMES": "Generic Statistical Message",
    "HANMOV": "Cargo/Goods Handling and Movement Message",
    "ICASRP": "Insurance Claim Assessment and Reporting Message",
    "ICSREP": "Integrated Consignment Status Report Message",
    "IFCSUM": "Forwarding and Consolidation Summary Message",
    "IFTCCA": "Forwarding and Transport Shipment Charge Calculation Message",
    "IFTDGN": "Dangerous Goods Notification Message",
    "IFTFCC": "International Transport Freight Costs and Other Charges Message",
    "IFTIAG": "Forwarding and Transport Dangerous Goods Acknowledgement Message",
    "IFTICL": "Forwarding and Transport Dangerous Goods Incident/Claim Notification Message",
    "IFTMAN": "Forwarding and Transport Manifest Message",
    "IFTMBC": "Forwarding and Transport Movement Booking Confirmation Message",
    "IFTMBF": "Forwarding and Transport Movement Booking Request Message",
    "IFTMBP": "Forwarding and Transport Pre-Booking Request Message",
    "IFTMCA": "Forwarding and Transport Movement Cancellation Message",
    "IFTMCS": "Forwarding and Transport Movement Confirmation Message",
    "IFTMIN": "Forwarding and Transport Instructions Message",
    "IFTMSC": "Forwarding and Transport Movement Service Charges Message",
    "IFTSTA": "International Multimodal Status Report Message",
    "IFTSAI": "Forwarding and Transport Schedule and Availability Information Message",
    "IFTSFX": "Forwarding and Transport Status for Exports Message",
    "INVRPT": "Inventory Report Message",
    "INVOIC": "Invoice Message",
    "INVRPT": "Inventory Report Message",
    "IPPOMR": "Identity Proof of Posting and Mailing Report Message",
    "JAPRES": "Job Application Result Message",
    "JINFDE": "Job Information Demand Message",
    "JOBAPP": "Job Application Proposal Message",
    "JOBCON": "Job Order Confirmation Message",
    "JOBMOD": "Job Order Modification Message",
    "JOBOFF": "Job Order Message",
    "JUPREQ": "Justified Payment Request Message",
    "LEDGER": "Ledger Message",
    "LREACT": "Life Reinsurance Activity Message",
    "LRECLM": "Life Reinsurance Claims Message",
    "MEDPID": "Person Identification Message",
    "MEDRPT": "Medical Report Message",
    "MEDRUC": "Medical Resource Usage and Cost Message",
    "MEQPOS": "Means of Transport and Equipment Position Message",
    "MOVINS": "Stowage Instruction Message",
    "MSCONS": "Metered Services Consumption Report Message",
    "ORDCHG": "Purchase Order Change Request Message",
    "ORDERS": "Purchase Order Message",
    "ORDRSP": "Purchase Order Response Message",
    "OSTENQ": "Order Status Enquiry Message",
    "OSTRPT": "Order Status Report Message",
    "PARTIN": "Party Information Message",
    "PAXLST": "Passenger List Message",
    "PAYDUC": "Payroll Deductions Advice Message",
    "PAYEXT": "Extended Payment Order Message",
    "PAYMUL": "Multiple Payment Order Message",
    "PAYORD": "Payment Order Message",
    "PRICAT": "Price/Sales Catalogue Message",
    "PRIHIS": "Pricing History Message",
    "PROCST": "Project Cost Reporting Message",
    "PRODAT": "Product Data Message",
    "PRODEX": "Product Exchange Reconciliation Message",
    "PRPAID": "Insurance Premium Payment Message",
    "QALITY": "Quality Data Message",
    "QUOTES": "Quote Message",
    "RDRMES": "Raw Data Reporting Message",
    "REBORD": "Reinsurance Bordereau Message",
    "RECADV": "Receiving Advice Message",
    "RECALC": "Reinsurance Calculation Message",
    "RECECO": "Credit Risk Cover Order Message",
    "RECLAM": "Reinsurance Claims Message",
    "REMADV": "Remittance Advice Message",
    "REPREM": "Reinsurance Premium Message",
    "REQDOC": "Request for Document Message",
    "REQOTE": "Request for Quote Message",
    "RETACC": "Reinsurance Technical Account Message",
    "RETANN": "Announcement for Returns Message",
    "RETINS": "Instruction for Returns Message",
    "RPCALL": "Repair Call Message",
    "SANCRT": "International Movement of Goods Governmental Regulatory Message",
    "SLSFCT": "Sales Forecast Message",
    "SLSRPT": "Sales Data Report Message",
    "SOCADE": "Social Administration Message",
    "SSIMOD": "Modification of Identity Details Message",
    "SSRECH": "Worker's Insurance History Message",
    "SSREGW": "Notification of Registration of a Worker Message",
    "STATAC": "Statement of Account Message",
    "SUPCOT": "Superannuation Contributions Advice Message",
    "SUPMAN": "Superannuation Maintenance Message",
    "SUPRES": "Supplier Response Message",
    "TANSTA": "Tank Status Report Message",
    "TAXCON": "Tax Control Message",
    "TPFREP": "Terminal Performance Message",
    "UTILMD": "Utilities Master Data Message",
    "UTILTS": "Utility Time Series Message",
    "VATDEC": "Value Added Tax Message",
    "VESDEP": "Vessel Departure Message",
    "WASDIS": "Waste Disposal Information Message",
    "WKGRDC": "Work Grant Decision Message",
    "WKGRRE": "Work Grant Request Message",
}


# ── Data structures ────────────────────────────────────────────────────────────

@dataclass
class EDIElement:
    index: int
    value: str
    label: str = ""


@dataclass
class EDISegment:
    id: str
    name: str
    elements: list[EDIElement] = field(default_factory=list)
    raw: str = ""


@dataclass
class EDITransaction:
    set_id: str
    name: str
    control_number: str
    segments: list[EDISegment] = field(default_factory=list)


@dataclass
class EDIGroup:
    functional_id: str
    sender: str
    receiver: str
    date: str
    control_number: str
    transactions: list[EDITransaction] = field(default_factory=list)


@dataclass
class EDIInterchange:
    format: str  # "X12" or "EDIFACT"
    sender: str
    receiver: str
    date: str
    control_number: str
    groups: list[EDIGroup] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    raw_segments: list[EDISegment] = field(default_factory=list)


# ── X12 Parser ─────────────────────────────────────────────────────────────────

def _parse_x12(content: str) -> EDIInterchange:
    if not content.startswith("ISA"):
        raise ValueError("Not a valid X12 document: must start with ISA segment")

    element_sep = content[3]
    segment_term = content[105]
    component_sep = content[104]

    raw_segments = [s.strip() for s in content.split(segment_term) if s.strip()]

    interchange = EDIInterchange(
        format="X12",
        sender="",
        receiver="",
        date="",
        control_number="",
    )

    current_group: Optional[EDIGroup] = None
    current_transaction: Optional[EDITransaction] = None

    for raw in raw_segments:
        parts = raw.split(element_sep)
        seg_id = parts[0].strip()
        elements_raw = parts[1:]

        seg_info = X12_SEGMENTS.get(seg_id, {})
        seg_name = seg_info.get("name", seg_id)
        label_list: list[str] = seg_info.get("elements", [])

        elements = [
            EDIElement(
                index=i + 1,
                value=v,
                label=label_list[i] if i < len(label_list) else f"Element {i+1:02d}",
            )
            for i, v in enumerate(elements_raw)
        ]

        segment = EDISegment(id=seg_id, name=seg_name, elements=elements, raw=raw)
        interchange.raw_segments.append(segment)

        if seg_id == "ISA":
            if len(elements_raw) >= 16:
                interchange.sender = elements_raw[5].strip()
                interchange.receiver = elements_raw[7].strip()
                interchange.date = elements_raw[8].strip()
                interchange.control_number = elements_raw[12].strip()

        elif seg_id == "GS":
            func_id = elements_raw[0] if elements_raw else ""
            current_group = EDIGroup(
                functional_id=func_id,
                sender=elements_raw[1].strip() if len(elements_raw) > 1 else "",
                receiver=elements_raw[2].strip() if len(elements_raw) > 2 else "",
                date=elements_raw[3].strip() if len(elements_raw) > 3 else "",
                control_number=elements_raw[5].strip() if len(elements_raw) > 5 else "",
            )
            interchange.groups.append(current_group)

        elif seg_id == "ST":
            set_id = elements_raw[0].strip() if elements_raw else ""
            ctrl = elements_raw[1].strip() if len(elements_raw) > 1 else ""
            tx_name = X12_TRANSACTION_SETS.get(set_id, f"Transaction {set_id}")
            current_transaction = EDITransaction(
                set_id=set_id,
                name=tx_name,
                control_number=ctrl,
            )
            if current_group:
                current_group.transactions.append(current_transaction)
            else:
                if not interchange.groups:
                    interchange.groups.append(
                        EDIGroup("", "", "", "", "", [current_transaction])
                    )
                else:
                    interchange.groups[0].transactions.append(current_transaction)

        if current_transaction is not None:
            current_transaction.segments.append(segment)

    return interchange


# ── EDIFACT Parser ─────────────────────────────────────────────────────────────

def _parse_edifact(content: str) -> EDIInterchange:
    # Parse UNA if present to get delimiters
    element_sep = "+"
    component_sep = ":"
    decimal_mark = "."
    release_char = "?"
    segment_term = "'"

    if content.startswith("UNA"):
        una = content[3:9]
        if len(una) >= 6:
            component_sep = una[0]
            element_sep = una[1]
            decimal_mark = una[2]
            release_char = una[3]
            segment_term = una[5]
        content = content[9:].lstrip()

    raw_segments = [s.strip() for s in content.split(segment_term) if s.strip()]

    interchange = EDIInterchange(
        format="EDIFACT",
        sender="",
        receiver="",
        date="",
        control_number="",
    )

    current_group: Optional[EDIGroup] = None
    current_transaction: Optional[EDITransaction] = None

    for raw in raw_segments:
        parts = raw.split(element_sep)
        seg_id = parts[0].strip()
        elements_raw = parts[1:]

        seg_info = EDIFACT_SEGMENTS.get(seg_id, {})
        seg_name = seg_info.get("name", seg_id)
        label_list: list[str] = seg_info.get("elements", [])

        elements = [
            EDIElement(
                index=i + 1,
                value=v,
                label=label_list[i] if i < len(label_list) else f"Element {i+1:02d}",
            )
            for i, v in enumerate(elements_raw)
        ]

        segment = EDISegment(id=seg_id, name=seg_name, elements=elements, raw=raw)
        interchange.raw_segments.append(segment)

        if seg_id == "UNB":
            # UNB+UNOA:2+SENDER:1+RECEIVER:1+231015:1200+1'
            sender_parts = elements_raw[1].split(component_sep) if len(elements_raw) > 1 else []
            recv_parts = elements_raw[2].split(component_sep) if len(elements_raw) > 2 else []
            date_parts = elements_raw[3].split(component_sep) if len(elements_raw) > 3 else []
            interchange.sender = sender_parts[0] if sender_parts else ""
            interchange.receiver = recv_parts[0] if recv_parts else ""
            interchange.date = date_parts[0] if date_parts else ""
            interchange.control_number = elements_raw[4].strip() if len(elements_raw) > 4 else ""

        elif seg_id == "UNG":
            func_id = elements_raw[0] if elements_raw else ""
            current_group = EDIGroup(
                functional_id=func_id,
                sender=elements_raw[1].split(component_sep)[0] if len(elements_raw) > 1 else "",
                receiver=elements_raw[2].split(component_sep)[0] if len(elements_raw) > 2 else "",
                date=elements_raw[3].split(component_sep)[0] if len(elements_raw) > 3 else "",
                control_number=elements_raw[4].strip() if len(elements_raw) > 4 else "",
            )
            interchange.groups.append(current_group)

        elif seg_id == "UNH":
            ctrl = elements_raw[0].strip() if elements_raw else ""
            msg_id_parts = elements_raw[1].split(component_sep) if len(elements_raw) > 1 else []
            msg_type = msg_id_parts[0] if msg_id_parts else ""
            msg_name = EDIFACT_MESSAGE_TYPES.get(msg_type, f"Message {msg_type}")
            current_transaction = EDITransaction(
                set_id=msg_type,
                name=msg_name,
                control_number=ctrl,
            )
            if current_group:
                current_group.transactions.append(current_transaction)
            else:
                if not interchange.groups:
                    interchange.groups.append(
                        EDIGroup("", "", "", "", "", [current_transaction])
                    )
                else:
                    interchange.groups[0].transactions.append(current_transaction)

        if current_transaction is not None:
            current_transaction.segments.append(segment)

    return interchange


# ── Public API ─────────────────────────────────────────────────────────────────

def detect_format(content: str) -> str:
    content = content.lstrip()
    if content.startswith("ISA"):
        return "X12"
    if content.startswith("UNA") or content.startswith("UNB"):
        return "EDIFACT"
    return "UNKNOWN"


def parse_edi(content: str) -> EDIInterchange:
    content = content.strip()
    fmt = detect_format(content)
    if fmt == "X12":
        return _parse_x12(content)
    if fmt == "EDIFACT":
        return _parse_edifact(content)
    raise ValueError(
        f"Unrecognized EDI format. Content starts with: {content[:20]!r}. "
        "Expected X12 (starts with 'ISA') or EDIFACT (starts with 'UNA'/'UNB')."
    )


def interchange_to_dict(ix: EDIInterchange) -> dict:
    return {
        "format": ix.format,
        "sender": ix.sender,
        "receiver": ix.receiver,
        "date": ix.date,
        "control_number": ix.control_number,
        "errors": ix.errors,
        "groups": [
            {
                "functional_id": g.functional_id,
                "sender": g.sender,
                "receiver": g.receiver,
                "date": g.date,
                "control_number": g.control_number,
                "transactions": [
                    {
                        "set_id": t.set_id,
                        "name": t.name,
                        "control_number": t.control_number,
                        "segments": [
                            {
                                "id": s.id,
                                "name": s.name,
                                "raw": s.raw,
                                "elements": [
                                    {"index": e.index, "label": e.label, "value": e.value}
                                    for e in s.elements
                                    if e.value
                                ],
                            }
                            for s in t.segments
                        ],
                    }
                    for t in g.transactions
                ],
            }
            for g in ix.groups
        ],
        "all_segments": [
            {
                "id": s.id,
                "name": s.name,
                "raw": s.raw,
                "elements": [
                    {"index": e.index, "label": e.label, "value": e.value}
                    for e in s.elements
                    if e.value
                ],
            }
            for s in ix.raw_segments
        ],
    }
