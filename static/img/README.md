# Static Images Directory

This directory contains static images for the Water Billing Management System.

## Directory Structure

- `logo/` - System logos and branding
- `icons/` - Custom icons and favicons
- `backgrounds/` - Background images
- `placeholders/` - Placeholder images

## Image Guidelines

- Use optimized images (WebP, PNG, JPG)
- Keep file sizes under 500KB for web performance
- Use descriptive filenames
- Include alt text for accessibility

## Default Images Needed

1. **System Logo** - `logo/wbms-logo.png`
2. **Favicon** - `icons/favicon.ico`
3. **Default Avatar** - `placeholders/default-avatar.png`
4. **No Image Placeholder** - `placeholders/no-image.png`

## Usage

Images can be referenced in templates using:
```html
{% load static %}
<img src="{% static 'img/logo/wbms-logo.png' %}" alt="WBMS Logo">
```
