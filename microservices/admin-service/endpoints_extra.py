# Continúa el archivo server.py del admin-service
# Agregar estos endpoints AL FINAL del archivo server.py (antes del if __main__)

# ==================== CENTROS DE SALUD ====================

@app.get("/api/centros-salud", response_model=SuccessResponse[list[CentroSaludResponse]])
async def list_centros_salud(
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Listar centros de salud"""
    centros = await db.centros_salud.find({}, {"_id": 0}).to_list(1000)
    return SuccessResponse(
        message="Centros de salud obtenidos",
        data=[CentroSaludResponse(**c) for c in centros]
    )

@app.post("/api/centros-salud",
          response_model=SuccessResponse[CentroSaludResponse],
          status_code=status.HTTP_201_CREATED)
async def create_centro_salud(
    centro: CentroSaludCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Crear centro de salud con código autoincremental"""
    if not centro.codigo or centro.codigo == "AUTO":
        centro.codigo = await generate_codigo(db, "centros_salud", "CS")
    
    existing = await db.centros_salud.find_one({"codigo": centro.codigo})
    if existing:
        raise ConflictException("Centro de salud", "código")
    
    centro_dict = centro.model_dump()
    centro_dict["created_at"] = datetime.now(timezone.utc)
    await db.centros_salud.insert_one(centro_dict)
    
    return SuccessResponse(
        message="Centro de salud creado exitosamente",
        data=CentroSaludResponse(**centro_dict)
    )

@app.put("/api/centros-salud/{codigo}", response_model=SuccessResponse[CentroSaludResponse])
async def update_centro_salud(
    codigo: str,
    centro: CentroSaludCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Actualizar centro de salud"""
    result = await db.centros_salud.update_one(
        {"codigo": codigo},
        {"$set": centro.model_dump()}
    )
    if result.matched_count == 0:
        raise NotFoundException("Centro de salud", codigo)
    
    updated = await db.centros_salud.find_one({"codigo": codigo}, {"_id": 0})
    return SuccessResponse(
        message="Centro de salud actualizado",
        data=CentroSaludResponse(**updated)
    )

@app.delete("/api/centros-salud/{codigo}", response_model=SuccessResponse[None])
async def delete_centro_salud(
    codigo: str,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Eliminar centro de salud"""
    result = await db.centros_salud.delete_one({"codigo": codigo})
    if result.deleted_count == 0:
        raise NotFoundException("Centro de salud", codigo)
    return SuccessResponse(message="Centro de salud eliminado")

# ==================== PACIENTES ====================

@app.get("/api/pacientes", response_model=SuccessResponse[list[PacienteResponse]])
async def list_pacientes(
    search: Optional[str] = Query(None, description="Buscar por CI, apellidos o nombres"),
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Listar pacientes con búsqueda opcional"""
    query = {}
    if search:
        query["$or"] = [
            {"ci": {"$regex": search, "$options": "i"}},
            {"apellido_paterno": {"$regex": search, "$options": "i"}},
            {"apellido_materno": {"$regex": search, "$options": "i"}},
            {"nombres": {"$regex": search, "$options": "i"}}
        ]
    
    pacientes = await db.pacientes.find(query, {"_id": 0}).to_list(1000)
    return SuccessResponse(
        message="Pacientes obtenidos",
        data=[PacienteResponse(**p) for p in pacientes]
    )

@app.post("/api/pacientes",
          response_model=SuccessResponse[PacienteResponse],
          status_code=status.HTTP_201_CREATED)
async def create_paciente(
    paciente: PacienteCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Crear paciente"""
    existing = await db.pacientes.find_one({"ci": paciente.ci})
    if existing:
        raise ConflictException("Paciente", "CI")
    
    paciente_dict = paciente.model_dump()
    paciente_dict["created_at"] = datetime.now(timezone.utc)
    await db.pacientes.insert_one(paciente_dict)
    
    return SuccessResponse(
        message="Paciente creado exitosamente",
        data=PacienteResponse(**paciente_dict)
    )

@app.put("/api/pacientes/{ci}", response_model=SuccessResponse[PacienteResponse])
async def update_paciente(
    ci: str,
    paciente: PacienteCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Actualizar paciente completo"""
    result = await db.pacientes.update_one(
        {"ci": ci},
        {"$set": paciente.model_dump()}
    )
    if result.matched_count == 0:
        raise NotFoundException("Paciente", ci)
    
    updated = await db.pacientes.find_one({"ci": ci}, {"_id": 0})
    return SuccessResponse(
        message="Paciente actualizado",
        data=PacienteResponse(**updated)
    )

@app.patch("/api/pacientes/{ci}/telefono", response_model=SuccessResponse[PacienteResponse])
async def update_paciente_telefono(
    ci: str,
    update: PacienteUpdate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Actualizar solo teléfono del paciente"""
    result = await db.pacientes.update_one(
        {"ci": ci},
        {"$set": {"telefono": update.telefono}}
    )
    if result.matched_count == 0:
        raise NotFoundException("Paciente", ci)
    
    updated = await db.pacientes.find_one({"ci": ci}, {"_id": 0})
    return SuccessResponse(
        message="Teléfono actualizado",
        data=PacienteResponse(**updated)
    )

@app.delete("/api/pacientes/{ci}", response_model=SuccessResponse[None])
async def delete_paciente(
    ci: str,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Eliminar paciente"""
    result = await db.pacientes.delete_one({"ci": ci})
    if result.deleted_count == 0:
        raise NotFoundException("Paciente", ci)
    return SuccessResponse(message="Paciente eliminado")

# ==================== TIPOS FLORA ====================

@app.get("/api/tipos-flora", response_model=SuccessResponse[list[TipoFloraResponse]])
async def list_tipos_flora(
    vigente: Optional[bool] = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Listar tipos de flora microbiana"""
    query = {}
    if vigente is not None:
        query["vigente"] = vigente
    
    tipos = await db.tipos_flora.find(query, {"_id": 0}).to_list(1000)
    return SuccessResponse(
        message="Tipos de flora obtenidos",
        data=[TipoFloraResponse(**t) for t in tipos]
    )

@app.post("/api/tipos-flora",
          response_model=SuccessResponse[TipoFloraResponse],
          status_code=status.HTTP_201_CREATED)
async def create_tipo_flora(
    tipo: TipoFloraCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Crear tipo de flora con código autoincremental"""
    if not tipo.codigo or tipo.codigo == "AUTO":
        tipo.codigo = await generate_codigo(db, "tipos_flora", "TF")
    
    existing = await db.tipos_flora.find_one({"codigo": tipo.codigo})
    if existing:
        raise ConflictException("Tipo de flora", "código")
    
    tipo_dict = tipo.model_dump()
    tipo_dict["created_at"] = datetime.now(timezone.utc)
    await db.tipos_flora.insert_one(tipo_dict)
    
    return SuccessResponse(
        message="Tipo de flora creado exitosamente",
        data=TipoFloraResponse(**tipo_dict)
    )

@app.put("/api/tipos-flora/{codigo}", response_model=SuccessResponse[TipoFloraResponse])
async def update_tipo_flora(
    codigo: str,
    tipo: TipoFloraCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Actualizar tipo de flora"""
    result = await db.tipos_flora.update_one(
        {"codigo": codigo},
        {"$set": tipo.model_dump()}
    )
    if result.matched_count == 0:
        raise NotFoundException("Tipo de flora", codigo)
    
    updated = await db.tipos_flora.find_one({"codigo": codigo}, {"_id": 0})
    return SuccessResponse(
        message="Tipo de flora actualizado",
        data=TipoFloraResponse(**updated)
    )

@app.delete("/api/tipos-flora/{codigo}", response_model=SuccessResponse[None])
async def delete_tipo_flora(
    codigo: str,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Eliminar tipo de flora"""
    result = await db.tipos_flora.delete_one({"codigo": codigo})
    if result.deleted_count == 0:
        raise NotFoundException("Tipo de flora", codigo)
    return SuccessResponse(message="Tipo de flora eliminado")

# ==================== DIAGNOSTICOS ====================

@app.get("/api/diagnosticos", response_model=SuccessResponse[list[DiagnosticoResponse]])
async def list_diagnosticos(
    vigente: Optional[bool] = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Listar diagnósticos"""
    query = {}
    if vigente is not None:
        query["vigente"] = vigente
    
    diagnosticos = await db.diagnosticos.find(query, {"_id": 0}).to_list(1000)
    return SuccessResponse(
        message="Diagnósticos obtenidos",
        data=[DiagnosticoResponse(**d) for d in diagnosticos]
    )

@app.post("/api/diagnosticos",
          response_model=SuccessResponse[DiagnosticoResponse],
          status_code=status.HTTP_201_CREATED)
async def create_diagnostico(
    diagnostico: DiagnosticoCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Crear diagnóstico con código autoincremental"""
    if not diagnostico.codigo or diagnostico.codigo == "AUTO":
        diagnostico.codigo = await generate_codigo(db, "diagnosticos", "DG")
    
    existing = await db.diagnosticos.find_one({"codigo": diagnostico.codigo})
    if existing:
        raise ConflictException("Diagnóstico", "código")
    
    diag_dict = diagnostico.model_dump()
    diag_dict["created_at"] = datetime.now(timezone.utc)
    await db.diagnosticos.insert_one(diag_dict)
    
    return SuccessResponse(
        message="Diagnóstico creado exitosamente",
        data=DiagnosticoResponse(**diag_dict)
    )

@app.put("/api/diagnosticos/{codigo}", response_model=SuccessResponse[DiagnosticoResponse])
async def update_diagnostico(
    codigo: str,
    diagnostico: DiagnosticoCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Actualizar diagnóstico"""
    result = await db.diagnosticos.update_one(
        {"codigo": codigo},
        {"$set": diagnostico.model_dump()}
    )
    if result.matched_count == 0:
        raise NotFoundException("Diagnóstico", codigo)
    
    updated = await db.diagnosticos.find_one({"codigo": codigo}, {"_id": 0})
    return SuccessResponse(
        message="Diagnóstico actualizado",
        data=DiagnosticoResponse(**updated)
    )

@app.delete("/api/diagnosticos/{codigo}", response_model=SuccessResponse[None])
async def delete_diagnostico(
    codigo: str,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Eliminar diagnóstico"""
    result = await db.diagnosticos.delete_one({"codigo": codigo})
    if result.deleted_count == 0:
        raise NotFoundException("Diagnóstico", codigo)
    return SuccessResponse(message="Diagnóstico eliminado")

# ==================== BETHESDA ====================

@app.get("/api/bethesda", response_model=SuccessResponse[list[BethesdaResponse]])
async def list_bethesda(
    vigente: Optional[bool] = Query(None),
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(get_current_user)
):
    """Listar bethesda"""
    query = {}
    if vigente is not None:
        query["vigente"] = vigente
    
    bethesda = await db.bethesda.find(query, {"_id": 0}).to_list(1000)
    return SuccessResponse(
        message="Bethesda obtenidos",
        data=[BethesdaResponse(**b) for b in bethesda]
    )

@app.post("/api/bethesda",
          response_model=SuccessResponse[BethesdaResponse],
          status_code=status.HTTP_201_CREATED)
async def create_bethesda(
    bethesda: BethesdaCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Crear bethesda con código autoincremental"""
    if not bethesda.codigo or bethesda.codigo == "AUTO":
        bethesda.codigo = await generate_codigo(db, "bethesda", "BE")
    
    existing = await db.bethesda.find_one({"codigo": bethesda.codigo})
    if existing:
        raise ConflictException("Bethesda", "código")
    
    beth_dict = bethesda.model_dump()
    beth_dict["created_at"] = datetime.now(timezone.utc)
    await db.bethesda.insert_one(beth_dict)
    
    return SuccessResponse(
        message="Bethesda creado exitosamente",
        data=BethesdaResponse(**beth_dict)
    )

@app.put("/api/bethesda/{codigo}", response_model=SuccessResponse[BethesdaResponse])
async def update_bethesda(
    codigo: str,
    bethesda: BethesdaCreate,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Actualizar bethesda"""
    result = await db.bethesda.update_one(
        {"codigo": codigo},
        {"$set": bethesda.model_dump()}
    )
    if result.matched_count == 0:
        raise NotFoundException("Bethesda", codigo)
    
    updated = await db.bethesda.find_one({"codigo": codigo}, {"_id": 0})
    return SuccessResponse(
        message="Bethesda actualizado",
        data=BethesdaResponse(**updated)
    )

@app.delete("/api/bethesda/{codigo}", response_model=SuccessResponse[None])
async def delete_bethesda(
    codigo: str,
    db: AsyncIOMotorDatabase = Depends(get_admin_db),
    current_user: dict = Depends(require_admin)
):
    """Eliminar bethesda"""
    result = await db.bethesda.delete_one({"codigo": codigo})
    if result.deleted_count == 0:
        raise NotFoundException("Bethesda", codigo)
    return SuccessResponse(message="Bethesda eliminado")
