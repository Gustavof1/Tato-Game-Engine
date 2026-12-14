cmake_minimum_required(VERSION 3.28)
# Assimp 6.0.5 (see THIRD_PARTY.md) dereferences an optional glTF 2 skin
# accessor. Adapt the downloaded source in the build tree, after hash
# verification. Revisit these workarounds when changing the dependency pin.
set(file "code/AssetLib/glTF2/glTF2Importer.cpp")
file(READ "${file}" importer)
if(importer MATCHES "Tato skin compatibility")
    return()
endif()

# Check each anchor before writing so a new upstream implementation cannot
# silently receive half a fix. Bracket arguments preserve the C++ punctuation.
function(replace_in_importer original replacement)
    string(FIND "${importer}" "${original}" offset)
    if(offset EQUAL -1)
        message(FATAL_ERROR "Review AssimpSkin.cmake against the selected Assimp version")
    endif()
    string(REPLACE "${original}" "${replacement}" modified "${importer}")
    set(importer "${modified}" PARENT_SCOPE)
endfunction()

replace_in_importer([=[node.skin->inverseBindMatrices->ExtractData(pbindMatrices, nullptr);]=]
[=[// Tato skin compatibility. Omitted inverse bind matrices mean identity.
                    if (node.skin->inverseBindMatrices) {
                        if (node.skin->inverseBindMatrices->count < numBones)
                            throw DeadlyImportError("GLTF: Too few inverse bind matrices");
                        node.skin->inverseBindMatrices->ExtractData(pbindMatrices, nullptr);
                    }]=])
replace_in_importer([=[GetNodeTransform(bone->mOffsetMatrix, *joint);]=]
[=[bone->mOffsetMatrix = aiMatrix4x4();]=])
replace_in_importer([=[CopyValue(pbindMatrices[i], bone->mOffsetMatrix);]=]
[=[if (pbindMatrices) CopyValue(pbindMatrices[i], bone->mOffsetMatrix);]=])

# Use the same fallback ID as ImportNode and CreateNodeAnim for unnamed
# joints. A generated "bone_N" label would have no corresponding node.
replace_in_importer([=[bone->mName = (kDefaultName + postfix);]=]
[=[bone->mName = joint->id.empty() ? (kDefaultName + postfix) : joint->id;]=])

# glTF also allows normalized byte/short weights. Reuse the importer's
# existing four-channel conversion so raw packed bytes never become floats.
replace_in_importer([=[num_vertices = attr.weight[w]->ExtractData(weights[w], vertexRemappingTablePtr);]=]
[=[const auto type = attr.weight[w]->componentType;
        if (type == glTF2::ComponentType_UNSIGNED_BYTE || type == glTF2::ComponentType_UNSIGNED_SHORT) {
            std::unique_ptr<aiColor4D[]> decoded(type == glTF2::ComponentType_UNSIGNED_BYTE
                ? GetVertexColorsForType<unsigned char>(attr.weight[w], vertexRemappingTablePtr)
                : GetVertexColorsForType<unsigned short>(attr.weight[w], vertexRemappingTablePtr));
            num_vertices = vertexRemappingTablePtr ? vertexRemappingTablePtr->size() : attr.weight[w]->count;
            weights[w] = new Weights[num_vertices];
            for (size_t v = 0; v < num_vertices; ++v) {
                const auto &c = decoded[v];
                weights[w][v] = Weights{{c.r, c.g, c.b, c.a}};
            }
        } else {
            num_vertices = attr.weight[w]->ExtractData(weights[w], vertexRemappingTablePtr);
        }]=])

# Assimp stores a single skin on each aiMesh. Replacing it in place loses
# the original palette and allocations for every earlier node instance.
replace_in_importer([=[mesh->mNumBones = static_cast<unsigned int>(numBones);]=]
[=[if (mesh->mBones)
                        throw DeadlyImportError("GLTF: Export a distinct mesh for each skinned node");
                    mesh->mNumBones = static_cast<unsigned int>(numBones);]=])
file(WRITE "${file}" "${importer}")
