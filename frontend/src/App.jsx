
const addField = async (event) => {
  event.preventDefault();
  setFieldError("");
  setSavingField(true);

  try {
    const field = await apiRequest("/api/fields", {
      method: "POST",
      body: JSON.stringify({
        name: newFieldName,
        crop: newFieldCrop,
        area_hectares: Number(newFieldArea),
        planting_date: newFieldPlantingDate,
        soil_type: newFieldSoil,
        fertilizer_used: newFieldFertilizer,
        irrigation_type: newFieldIrrigation,
      }),
    });

    setFields((current) => [field, ...current]);
    setSearch("");
    setCropFilter("All crops");
    setNewFieldName("");
    setNewFieldArea("");
    setShowNewField(false);
    showNotice(`${field.name} saved with a live yield estimate`);
  } catch (requestError) {
    setFieldError(requestError.message);
  } finally {
    setSavingField(false);
  }
};
