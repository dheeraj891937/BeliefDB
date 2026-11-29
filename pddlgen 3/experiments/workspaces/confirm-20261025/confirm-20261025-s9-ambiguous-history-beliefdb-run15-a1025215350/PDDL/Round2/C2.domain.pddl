(define (domain crane-blocks-c2)
  (:requirements :strips :typing :negative-preconditions)
  (:types crane block table - object)
  (:predicates
    (clear ?b - block)
    (flagged ?b - block)
    (handempty ?c - crane)
    (heavy ?b - block)
    (heavy-capable ?c - crane)
    (marked ?b - block)
    (on ?top - block ?bottom - block)
    (ontable ?b - block ?t - table)
    (sealed ?b - block)
    (table-full ?t - table)
    (holding ?c - crane ?b - block)
  )

  (:action pick-up-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (heavy ?b)))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action pick-up-heavy-from-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (handempty ?c) (clear ?b) (ontable ?b ?t) (heavy ?b) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?b)) (not (ontable ?b ?t)) (holding ?c ?b) (not (table-full ?t)))
  )

  (:action unstack
    :parameters (?c - crane ?top - block ?bottom - block)
    :precondition (and (handempty ?c) (clear ?top) (on ?top ?bottom) (not (heavy ?top)))
    :effect (and (not (handempty ?c)) (not (clear ?top)) (not (on ?top ?bottom)) (holding ?c ?top) (clear ?bottom))
  )

  (:action unstack-heavy
    :parameters (?c - crane ?top - block ?bottom - block)
    :precondition (and (handempty ?c) (clear ?top) (on ?top ?bottom) (heavy ?top) (heavy-capable ?c))
    :effect (and (not (handempty ?c)) (not (clear ?top)) (not (on ?top ?bottom)) (holding ?c ?top) (clear ?bottom))
  )

  (:action put-down-on-table
    :parameters (?c - crane ?b - block ?t - table)
    :precondition (and (holding ?c ?b) (not (table-full ?t)))
    :effect (and (handempty ?c) (clear ?b) (ontable ?b ?t) (not (holding ?c ?b)) (table-full ?t))
  )

  (:action stack
    :parameters (?c - crane ?top - block ?bottom - block)
    :precondition (and (holding ?c ?top) (clear ?bottom) (not (marked ?bottom)) (not (sealed ?top)) (not (heavy ?top)))
    :effect (and (handempty ?c) (clear ?top) (on ?top ?bottom) (not (holding ?c ?top)) (not (clear ?bottom)))
  )

  (:action stack-heavy
    :parameters (?c - crane ?top - block ?bottom - block)
    :precondition (and (holding ?c ?top) (clear ?bottom) (not (marked ?bottom)) (not (sealed ?top)) (heavy ?top) (heavy-capable ?c))
    :effect (and (handempty ?c) (clear ?top) (on ?top ?bottom) (not (holding ?c ?top)) (not (clear ?bottom)))
  )
)
