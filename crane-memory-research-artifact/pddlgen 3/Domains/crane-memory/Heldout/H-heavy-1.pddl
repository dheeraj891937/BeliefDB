(define (problem hh1)
  (:domain crane-memory)
  (:objects
    c1 - crane
    t1 - table
    h b - block
  )
  (:init
    (handempty c1)
    (heavy h)
    (ontable h t1)
    (ontable b t1)
    (clear h)
    (clear b)
  )
  (:goal (and
    (on h b)
  ))
)
