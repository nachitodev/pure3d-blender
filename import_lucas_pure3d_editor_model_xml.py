import bpy
import xml.etree.ElementTree
import os
import mathutils

class Joint:
	def __init__(Self, Name):
		Self.Name = Name

BlenderToXML = mathutils.Matrix(((1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1)))
XMLToBlender = BlenderToXML.copy()
XMLToBlender.invert()

VertexNames = ["Vertex3", "Vertex2", "Vertex1"]

if hasattr(mathutils.Matrix, "__matmul__"):#>= 2.80
	MultiplyMatrices = mathutils.Matrix.__matmul__
else:
	def MultiplyMatrices(Matrix1, Matrix2):
		return Matrix1 * Matrix2

def Load(Operator, Context, filepath):
	ElementTree = xml.etree.ElementTree.parse(filepath)
	RootElement = ElementTree.getroot()
	Scene = bpy.context.scene
	Joints2 = []
	Joints3 = {}
	Shaders = {}
	Textures = {}
	
	if bpy.app.version >= (2, 80, 0):#HACK
		from bpy_extras import node_shader_utils
	
	if hasattr(Context, "view_layer"):#>= 2.80
		view_layer = Context.view_layer
		collection = view_layer.active_layer_collection.collection
	else:
		collection = None
		
	for Element in RootElement:
		if Element.tag == "Joint":
			JointName = Element.attrib["Name"]
			Joint2 = Joint(JointName)
			Joint2.RestPose = XMLToBlender
			for Element2 in Element:
				if Element2.tag == "Scale":
					Joint2.RestPose = MultiplyMatrices(MultiplyMatrices(MultiplyMatrices(mathutils.Matrix.Scale(float(Element2.attrib["X"]),4,(1,0,0)),mathutils.Matrix.Scale(float(Element2.attrib["Y"]),4,(0,1,0))),mathutils.Matrix.Scale(float(Element2.attrib["Z"]),4,(0,0,1))),Joint2.RestPose)
				elif Element2.tag == "Rotation":
					Joint2.RestPose = MultiplyMatrices(mathutils.Quaternion((float(Element2.attrib["W"]),float(Element2.attrib["X"]),float(Element2.attrib["Y"]),float(Element2.attrib["Z"]))).to_matrix().to_4x4(),Joint2.RestPose)
				elif Element2.tag == "Translation":
					Joint2.RestPose = MultiplyMatrices(mathutils.Matrix.Translation((float(Element2.attrib["X"]),float(Element2.attrib["Y"]),float(Element2.attrib["Z"]))),Joint2.RestPose)
			Joint2.RestPose = MultiplyMatrices(BlenderToXML,Joint2.RestPose)
			if "Parent" in Element.attrib:
				ParentName = Element.attrib["Parent"]
				Joint2.AbsoluteRestPose = MultiplyMatrices(Joints3[ParentName].AbsoluteRestPose,Joint2.RestPose)
			else:
				Joint2.AbsoluteRestPose = Joint2.RestPose
			Joints2.append(Joint2)
			Joints3[JointName] = Joint2
		elif Element.tag == "Shader":
			ShaderName = Element.attrib["Name"]
			Material = bpy.data.materials.new(ShaderName)
			if bpy.app.version < (2, 80, 0):
				Material.specular_intensity = 0
			if "TextureName" in Element.attrib:
				TextureName = Element.attrib["TextureName"]
				if TextureName in Textures:
					Texture = Textures[TextureName]
				else:
					try:
						Image = bpy.data.images.load(os.path.join(os.path.dirname(filepath),TextureName)+".png")
					except:
						Image = None
					if hasattr(Material, "texture_slots"):#< 2.80
						Texture = bpy.data.textures.new(TextureName,type="IMAGE")
						Texture.image = Image
					else:
						if not Image is None:
							Image.name = TextureName
							
						Texture = Image
				Textures[TextureName] = Texture
				if hasattr(Material, "texture_slots"):#< 2.80
					TextureSlot = Material.texture_slots.add()
					TextureSlot.texture = Texture
					TextureSlot.texture_coords = "UV"
					TextureSlot.use_map_color_diffuse = True
				else:
					Material.use_nodes = True
					ma_wrap = node_shader_utils.PrincipledBSDFWrapper(Material, is_readonly=False)
					ma_wrap.base_color_texture.image = Texture
					ma_wrap.base_color_texture.texcoords = "UV"
			if "Red" in Element.attrib:
				Material.diffuse_color = (float(Element.attrib["Red"])/255,float(Element.attrib["Green"])/255,float(Element.attrib["Blue"])/255,(float(Element.attrib["Alpha"])/255) if ("Alpha" in Element.attrib) else 1)[:len(Material.diffuse_color)]#>= 2.80
			Shaders[ShaderName] = Material
		elif Element.tag == "Mesh":
			if "Name" in Element.attrib:
				Name = Element.attrib["Name"]
			else:
				Name = ""
			
			# Buffers for from_pydata and foreach_set
			verts_coords = []
			verts_normals_dict = {}
			faces_indices = []
			faces_material_indices = []
			
			# Per-loop data for foreach_set
			loop_uvs = []
			loop_colors = []
			
			# Vertex Group data: vertex_group_name -> list of (vertex_index, weight)
			vgroup_data = {}
			
			current_vert_offset = 0
			material_index = 0
			has_normals = False
			has_uvs = False
			has_colors = False
			
			# 1. Collect all geometry data
			for Element4 in Element:
				if Element4.tag == "Shader":
					shader_verts_count = 0
					shader_uvs = [] # vertex-index-relative UVs for this shader
					shader_colors = [] # vertex-index-relative Colors for this shader
					
					if "Name" in Element4.attrib:
						ShaderName = Element4.attrib["Name"]
						if ShaderName in Shaders:
							Material = Shaders[ShaderName]
						else:
							Material = bpy.data.materials.new(ShaderName)
					else:
						Material = None
					
					# We'll add the material to the mesh later
					
					for Element2 in Element4:
						if Element2.tag == "Vertex":
							# Coords
							verts_coords.append((float(Element2.attrib["PositionX"]), float(Element2.attrib["PositionZ"]), float(Element2.attrib["PositionY"])))
							
							# Normals
							if "NormalX" in Element2.attrib:
								verts_normals_dict[current_vert_offset + shader_verts_count] = (float(Element2.attrib["NormalX"]), float(Element2.attrib["NormalZ"]), float(Element2.attrib["NormalY"]))
								has_normals = True
							
							# Per-vertex UV/Color (temporary, will be mapped to loops)
							if "U" in Element2.attrib:
								shader_uvs.append((float(Element2.attrib["U"]), float(Element2.attrib["V"])))
								has_uvs = True
							else:
								shader_uvs.append((0.0, 0.0))
								
							if "Red" in Element2.attrib:
								shader_colors.append((float(Element2.attrib["Red"])/255, float(Element2.attrib["Green"])/255, float(Element2.attrib["Blue"])/255, (float(Element2.attrib["Alpha"])/255) if ("Alpha" in Element2.attrib) else 1.0))
								has_colors = True
							else:
								shader_colors.append((1.0, 1.0, 1.0, 1.0))
							
							# Matrices / Vertex Groups
							for Element3 in Element2:
								if Element3.tag == "Matrix":
									MatrixName = Element3.attrib["Name"]
									if MatrixName not in vgroup_data:
										vgroup_data[MatrixName] = []
									vgroup_data[MatrixName].append((current_vert_offset + shader_verts_count, float(Element3.attrib["Weight"])))
							
							shader_verts_count += 1
							
						elif Element2.tag == "Primitive":
							# Vertex indices relative to the combined mesh
							v1 = current_vert_offset + int(Element2.attrib["Vertex3"])
							v2 = current_vert_offset + int(Element2.attrib["Vertex2"])
							v3 = current_vert_offset + int(Element2.attrib["Vertex1"])
							
							faces_indices.append((v1, v2, v3))
							faces_material_indices.append(material_index)
							
							# Map per-vertex UVs/Colors to loops
							for v_idx_rel in [int(Element2.attrib["Vertex3"]), int(Element2.attrib["Vertex2"]), int(Element2.attrib["Vertex1"])]:
								loop_uvs.extend(shader_uvs[v_idx_rel])
								loop_colors.extend(shader_colors[v_idx_rel])
					
					current_vert_offset += shader_verts_count
					material_index += 1

			# 2. Create the Mesh
			Mesh = bpy.data.meshes.new(Name)
			Mesh.from_pydata(verts_coords, [], faces_indices)
			
			# 3. Create the Object
			Object = bpy.data.objects.new(Name, Mesh)
			if "JointName" in Element.attrib:
				JointName = Element.attrib["JointName"]
				if JointName in Joints3:
					Object.matrix_world = Joints3[JointName].AbsoluteRestPose
			
			# 4. Apply Materials
			material_index = 0
			for Element4 in Element:
				if Element4.tag == "Shader":
					if "Name" in Element4.attrib:
						ShaderName = Element4.attrib["Name"]
						if ShaderName in Shaders:
							Mesh.materials.append(Shaders[ShaderName])
						else:
							Mesh.materials.append(bpy.data.materials.get(ShaderName))
					else:
						Mesh.materials.append(None)
			
			Mesh.polygons.foreach_set("material_index", faces_material_indices)
			Mesh.polygons.foreach_set("use_smooth", [True] * len(Mesh.polygons))

			# 5. Apply UVs
			if has_uvs:
				uv_layer = Mesh.uv_layers.new()
				uv_layer.data.foreach_set("uv", loop_uvs)
				
			# 6. Apply Colors
			if has_colors:
				if hasattr(Mesh, "vertex_colors"):
					color_layer = Mesh.vertex_colors.new()
					color_layer.data.foreach_set("color", [c for color in loop_colors for c in (color if isinstance(color, (list, tuple)) else [color])])
			
			# 7. Apply Vertex Groups
			for group_name, weights in vgroup_data.items():
				vg = Object.vertex_groups.new(name=group_name or "Group")
				for v_idx, weight in weights:
					vg.add([v_idx], weight, 'REPLACE')

			# 8. Finalize and Custom Normals
			if bpy.app.version >= (2, 74, 0):
				Mesh.validate(clean_customdata=False)
			else:
				Mesh.validate()
				
			Mesh.update()
			
			if has_normals:
				# Build loop normals list
				custom_normals = []
				for loop in Mesh.loops:
					custom_normals.append(verts_normals_dict.get(loop.vertex_index, (0.0, 0.0, 1.0)))
				
				if hasattr(Mesh, "normals_split_custom_set_from_corners"): # Blender 4.1+
					Mesh.normals_split_custom_set_from_corners(custom_normals)
				elif hasattr(Mesh, "normals_split_custom_set"): # Blender 2.74 - 4.0
					Mesh.normals_split_custom_set(custom_normals)
				
				if hasattr(Mesh, "use_auto_smooth"):
					Mesh.use_auto_smooth = True
			
			# 9. Link and Select
			if not collection is None:
				collection.objects.link(Object)
			else:
				Scene.objects.link(Object)
			if hasattr(Object, "select_set"):#>= 2.80
				Object.select_set(True)
			else:
				Object.select = True
	return {"FINISHED"}