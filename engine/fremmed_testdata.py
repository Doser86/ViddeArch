# Testdata: lager en IFC som fra et annet program (fiktive navn) – IFC2X3 eller IFC4, meter, vegger med fri profil og
# trekantnett, vindu, dør, dekke uten etasje og en dobbel GUID. Brukes av test_motor.py.
import ifcopenshell
import ifcopenshell.api as A
import ifcopenshell.guid  # noqa: F401
import ifcopenshell.util.placement
import numpy as np

api = A.run


def lag(sti, schema="IFC2X3"):
    # Lager en "fremmed" IFC (som fra et annet program): IFC2X3, meter, vegger med arbitrær profil og Brep, åpninger, dekke
    f=api("project.create_file", version=schema)
    if f.schema=="IFC2X3":
        import ifcopenshell.api.owner.settings as os_
        per=f.createIfcPerson(None,"Testesen","Ola"); org=f.createIfcOrganization(None,"Eksempel AS")
        po=f.createIfcPersonAndOrganization(per,org)
        app=f.createIfcApplication(org,"1.0","Annet CAD-program","ANNET")
        os_.get_user=lambda ff: po; os_.get_application=lambda ff: app
    p=api("root.create_entity", f, ifc_class="IfcProject", name="Fiktivt prosjekt")
    api("unit.assign_unit", f, units=[api("unit.add_si_unit", f, unit_type="LENGTHUNIT")])
    m=api("context.add_context", f, context_type="Model")
    body=api("context.add_context", f, context_type="Model", context_identifier="Body", target_view="MODEL_VIEW", parent=m)
    site=api("root.create_entity", f, ifc_class="IfcSite", name="Site"); b=api("root.create_entity", f, ifc_class="IfcBuilding", name="Building")
    st=api("root.create_entity", f, ifc_class="IfcBuildingStorey", name="Level 1")
    api("aggregate.assign_object", f, relating_object=p, products=[site]); api("aggregate.assign_object", f, relating_object=site, products=[b]); api("aggregate.assign_object", f, relating_object=b, products=[st])
    api("geometry.edit_object_placement", f, product=st, matrix=np.eye(4))
    lag=[("Cladding",0.022),("Studs",0.198),("Gypsum",0.0125)]
    mats=[api("material.add_material", f, name=n) for n,_ in lag]
    ls=api("material.add_material_set", f, name="Ext wall 232", set_type="IfcMaterialLayerSet")
    for mt,(n,t) in zip(mats,lag):
        l=api("material.add_layer", f, layer_set=ls, material=mt); api("material.edit_layer", f, layer=l, attributes={"LayerThickness": t})
    wt=api("root.create_entity", f, ifc_class="IfcWallType", name="Basic Wall:Ext 232")
    api("material.assign_material", f, products=[wt], type="IfcMaterialLayerSet", material=ls)
    T=sum(t for _,t in lag)
    def vegg(a,bb,h=2.7,brep=False):
        a=np.array(a,float); bb=np.array(bb,float); L=np.linalg.norm(bb-a); d=(bb-a)/L
        w=api("root.create_entity", f, ifc_class="IfcWallStandardCase" if f.schema=="IFC2X3" else "IfcWall", name="Basic Wall:Ext 232:1234")
        mtx=np.eye(4); mtx[:3,0]=[d[0],d[1],0]; mtx[:3,1]=[-d[1],d[0],0]; mtx[:3,3]=[a[0],a[1],0]
        api("geometry.edit_object_placement", f, product=w, matrix=mtx)
        if brep:
            # trekantet nett (som eksport fra andre programmer ofte gir)
            V=[(0,-T/2,0),(L,-T/2,0),(L,T/2,0),(0,T/2,0),(0,-T/2,h),(L,-T/2,h),(L,T/2,h),(0,T/2,h)]
            F=[(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)]
            pts=[f.createIfcCartesianPoint(v) for v in V]
            faces=[f.createIfcFace([f.createIfcFaceOuterBound(f.createIfcPolyLoop([pts[i] for i in t]),True)]) for t in F]
            item=f.createIfcFacetedBrep(f.createIfcClosedShell(faces))
            rep=f.createIfcShapeRepresentation(body,"Body","Brep",[item])
        else:
            prof=f.createIfcArbitraryClosedProfileDef("AREA",None,f.createIfcPolyline([f.createIfcCartesianPoint(c) for c in [(0.,-T/2),(L,-T/2),(L,T/2),(0.,T/2),(0.,-T/2)]]))
            item=f.createIfcExtrudedAreaSolid(prof,f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.,0.,0.)),None,None),f.createIfcDirection((0.,0.,1.)),h)
            rep=f.createIfcShapeRepresentation(body,"Body","SweptSolid",[item])
        w.Representation=f.createIfcProductDefinitionShape(None,None,[rep])
        api("type.assign_type", f, related_objects=[w], relating_type=wt)
        api("spatial.assign_container", f, relating_structure=st, products=[w])
        return w
    ws=[vegg((0,0),(10,0)),vegg((10,0),(10,7),brep=True),vegg((10,7),(0,7)),vegg((0,7),(0,0))]
    # vindu i første vegg
    def aapning(w, x, bw, bh, sill, klasse="IfcWindow"):
        o=api("root.create_entity", f, ifc_class="IfcOpeningElement")
        wm=np.array(ifcopenshell.util.placement.get_local_placement(w.ObjectPlacement))
        om=wm.copy(); om[:3,3]=wm[:3,3]+wm[:3,0]*x+np.array([0,0,sill])
        api("geometry.edit_object_placement", f, product=o, matrix=om)
        prof=f.createIfcRectangleProfileDef("AREA",None,f.createIfcAxis2Placement2D(f.createIfcCartesianPoint((bw/2,0.)),None),bw,1.0)
        item=f.createIfcExtrudedAreaSolid(prof,f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.,0.,0.)),None,None),f.createIfcDirection((0.,0.,1.)),bh)
        o.Representation=f.createIfcProductDefinitionShape(None,None,[f.createIfcShapeRepresentation(body,"Body","SweptSolid",[item])])
        api("feature.add_feature", f, feature=o, element=w)
        e=api("root.create_entity", f, ifc_class=klasse, name=klasse[3:]+" 1")
        e.OverallWidth=bw; e.OverallHeight=bh
        api("geometry.edit_object_placement", f, product=e, matrix=om)
        api("feature.add_filling", f, opening=o, element=e)
        api("spatial.assign_container", f, relating_structure=st, products=[e])
    pass
    aapning(ws[0],2,1.2,1.2,0.9); aapning(ws[0],6,0.9,2.1,0.0,"IfcDoor")
    # dekke uten etasjetilknytning og et proxy-objekt
    sl=api("root.create_entity", f, ifc_class="IfcSlab", name="Floor:Generic 200")
    prof=f.createIfcArbitraryClosedProfileDef("AREA",None,f.createIfcPolyline([f.createIfcCartesianPoint(c) for c in [(0.,0.),(10.,0.),(10.,7.),(0.,7.),(0.,0.)]]))
    item=f.createIfcExtrudedAreaSolid(prof,f.createIfcAxis2Placement3D(f.createIfcCartesianPoint((0.,0.,-0.2)),None,None),f.createIfcDirection((0.,0.,1.)),0.2)
    sl.Representation=f.createIfcProductDefinitionShape(None,None,[f.createIfcShapeRepresentation(body,"Body","SweptSolid",[item])])
    api("geometry.edit_object_placement", f, product=sl, matrix=np.eye(4))
    # dobbel GUID (vanlig feil)
    ws[3].GlobalId=ws[2].GlobalId
    f.write(sti)
    return sti

