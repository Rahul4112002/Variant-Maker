import streamlit as st
import pandas as pd
from io import BytesIO

st.set_page_config(page_title="Product Image Mapper", page_icon="🖼️", layout="wide")

st.title("🖼️ Product Image Mapper")
st.markdown("Upload product listing and dropbox image URLs files to map images to SKUs")

# File uploaders
col1, col2 = st.columns(2)

with col1:
    st.subheader("📄 Product Listing File")
    product_file = st.file_uploader("Upload CSV file", type=["csv"], key="product")

with col2:
    st.subheader("🔗 Dropbox Image URLs File")
    dropbox_file = st.file_uploader("Upload Excel file", type=["xlsx", "xls"], key="dropbox")

# Process files
if product_file and dropbox_file:
    # Read files
    product_df = pd.read_csv(product_file)
    
    # Get sheet names from Excel file
    xl = pd.ExcelFile(dropbox_file)
    sheet_names = xl.sheet_names
    
    # Sheet selector
    st.subheader("📋 Select Sheet from Dropbox Image URLs File")
    selected_sheet = st.selectbox("Choose a sheet:", sheet_names)
    
    if selected_sheet:
        # Read selected sheet
        dropbox_df = pd.read_excel(xl, sheet_name=selected_sheet)
        
        # Show preview of both files
        st.markdown("---")
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Product Listing Preview")
            st.dataframe(product_df.head(10), use_container_width=True)
            st.caption(f"Total rows: {len(product_df)}")
        
        with col2:
            st.subheader(f"Dropbox URLs Preview ({selected_sheet})")
            st.dataframe(dropbox_df.head(10), use_container_width=True)
            st.caption(f"Total rows: {len(dropbox_df)}")
        
        st.markdown("---")
        
        # Process button
        if st.button("🚀 Process and Map Images", type="primary"):
            with st.spinner("Processing..."):
                # Get column names
                all_columns = product_df.columns.tolist()
                
                # Find important column indices
                sku_col = 'SKU' if 'SKU' in all_columns else all_columns[0]
                handle_col = 'Handle' if 'Handle' in all_columns else None
                image_alt_col = 'Image Alt Text' if 'Image Alt Text' in all_columns else None
                image_src_col = 'Image Src' if 'Image Src' in all_columns else None
                image_pos_col = 'Image Position' if 'Image Position' in all_columns else None
                
                # Create dropbox SKU to images mapping
                # Column A is SKU, Column B onwards are image URLs
                dropbox_columns = dropbox_df.columns.tolist()
                sku_map = {}
                
                for _, row in dropbox_df.iterrows():
                    sku = str(row.iloc[0]).strip() if pd.notna(row.iloc[0]) else ""
                    if sku:
                        # Get all image URLs from columns B onwards
                        images = []
                        for i in range(1, len(dropbox_columns)):
                            val = row.iloc[i]
                            if pd.notna(val) and str(val).strip():
                                images.append(str(val).strip())
                        if images:
                            sku_map[sku] = images
                
                # Create new dataframe with expanded rows
                result_rows = []
                
                for idx, row in product_df.iterrows():
                    original_row = row.to_dict()
                    sku_value = str(original_row.get(sku_col, "")).strip()
                    handle_value = original_row.get(handle_col, "") if handle_col else ""
                    image_alt_value = original_row.get(image_alt_col, "") if image_alt_col else ""
                    
                    # Check if SKU has mapped images
                    if sku_value in sku_map:
                        images = sku_map[sku_value]
                        num_images = len(images)
                        
                        # Add first image to original row
                        if image_src_col:
                            original_row[image_src_col] = images[0]
                        if image_pos_col:
                            original_row[image_pos_col] = 1
                        result_rows.append(original_row)
                        
                        # Calculate how many blank rows to add (10 total - number of images)
                        blank_rows_count = max(0, 10 - num_images)
                        
                        # Add rows with remaining images (starting from 2nd image)
                        for img_idx, img_url in enumerate(images[1:], start=2):
                            new_row = {col: "" for col in all_columns}
                            new_row[sku_col] = sku_value
                            if handle_col:
                                new_row[handle_col] = handle_value
                            if image_alt_col:
                                new_row[image_alt_col] = image_alt_value
                            if image_src_col:
                                new_row[image_src_col] = img_url
                            if image_pos_col:
                                new_row[image_pos_col] = img_idx
                            result_rows.append(new_row)
                        
                        # Add remaining blank rows to make total 10
                        for i in range(blank_rows_count):
                            blank_row = {col: "" for col in all_columns}
                            blank_row[sku_col] = sku_value
                            if handle_col:
                                blank_row[handle_col] = handle_value
                            if image_alt_col:
                                blank_row[image_alt_col] = image_alt_value
                            result_rows.append(blank_row)
                    else:
                        # No images found, add original row then 10 blank rows
                        result_rows.append(original_row)
                        for i in range(10):
                            blank_row = {col: "" for col in all_columns}
                            blank_row[sku_col] = sku_value
                            if handle_col:
                                blank_row[handle_col] = handle_value
                            if image_alt_col:
                                blank_row[image_alt_col] = image_alt_value
                            result_rows.append(blank_row)
                
                # Create result dataframe
                result_df = pd.DataFrame(result_rows)
                
                st.success(f"✅ Processing complete! Total rows: {len(result_df)}")
                
                # Show preview
                st.subheader("📊 Result Preview")
                st.dataframe(result_df.head(50), use_container_width=True)
                
                # Stats
                st.info(f"📈 Statistics:\n- Original rows: {len(product_df)}\n- Result rows: {len(result_df)}\n- SKUs with images found: {len([s for s in product_df[sku_col].dropna().astype(str).str.strip() if s in sku_map])}")
                
                # Download button
                output = BytesIO()
                result_df.to_csv(output, index=False)
                output.seek(0)
                
                st.download_button(
                    label="📥 Download Result CSV",
                    data=output,
                    file_name="product_listing_with_images.csv",
                    mime="text/csv",
                    type="primary"
                )
else:
    st.info("👆 Please upload both files to proceed")

# Footer
st.markdown("---")
st.markdown("Made with ❤️ for Product List Automations")
