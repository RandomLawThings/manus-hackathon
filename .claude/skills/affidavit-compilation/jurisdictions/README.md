# Jurisdiction-Specific Rules

This folder contains affidavit formatting rules for different courts and jurisdictions.

## Available Jurisdictions

| File | Jurisdiction | Court |
|------|--------------|-------|
| `bc-supreme-court.md` | British Columbia | Supreme Court of British Columbia |
| `ontario-superior-court.md` | Ontario | Superior Court of Justice |

## Adding New Jurisdictions

1. Copy `_template.md` to a new file named `[jurisdiction]-[court].md`
2. Fill in all sections with jurisdiction-specific rules
3. Update this README to list the new jurisdiction

## Key Differences by Jurisdiction

| Element | BC Supreme Court | Ontario Superior Court |
|---------|------------------|------------------------|
| **Exhibit format** | Exhibit "A" | Exhibit "A" |
| **Jurat location** | City, Province | City/Municipality, Region |
| **Page numbering** | Required | Required, continuous |
| **Backsheet** | Not required | Required (paper) |
| **E-filing system** | Court Services Online | CaseLines |
| **Bookmarks** | Recommended | Required |

## Using Jurisdiction Rules

When the skill identifies the jurisdiction, it will:

1. Load the appropriate rules file
2. Apply exhibit labeling format
3. Guide exhibit stamp placement and text
4. Validate against jurisdiction requirements
5. Remind of filing-specific requirements

## Jurisdiction Not Listed?

If the user's jurisdiction isn't available:
1. Ask if they can provide the relevant court rules
2. Use general Canadian conventions as fallback
3. Recommend verifying requirements with the court
